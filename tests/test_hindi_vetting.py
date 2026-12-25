import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock
import hindi_vetting as h
from hindi_vetting.core import validate_register_data

REG = h.load_register()
def terms(text): return [f["term"] for f in h.vet_text(text, REG)]


def rule(rule_id, tier, action, source, **overrides):
    value = {
        "id": rule_id,
        "tier": tier,
        "action": action,
        "match_type": "phrase" if " " in source or "-" in source else "word",
        "source": source,
        "forms": [],
        "status": "approved",
        "severity": "none" if action == "preserve" else ("warn" if tier == 3 else "error"),
        "examples": [source],
        "counterexamples": [],
        "provenance": {
            "source": "internal-editorial",
            "license": "repo-default",
            "reviewed_by": "test",
            "reviewed_at": "2026-12-17",
            "rationale": "Test fixture.",
        },
    }
    if action == "replace":
        value.update({
            "pos": "phrase" if " " in source else "noun",
            "sense": "test sense",
            "preferred": "सुझाव",
            "alternatives": [],
        })
    value.update(overrides)
    return value


class VetTests(unittest.TestCase):
    def test_flags_exact_word(self):
        self.assertIn("साल", terms("हर साल निवेश"))
    def test_flags_inflected_forms(self):
        self.assertIn("साल", terms("कई सालों में"))
    def test_flags_without_nukta(self):
        self.assertIn("ज़्यादा", terms("ज्यादा"))
    def test_flags_precomposed_nukta(self):
        self.assertIn("ज़्यादा", terms("ज़्यादा"))
    def test_exact_only_not_stretched(self):
        self.assertEqual(terms("अगरचे"), [])
    def test_keep_phrase_masked(self):
        self.assertEqual(terms("अवसर लागत"), [])
    def test_frontmatter_and_urls_ignored(self):
        t = "---\ntitle: \"साल\"\n---\nपाठ [लिंक](https://x.in/साल) और (/guides/साल/)\n"
        self.assertEqual(terms(t), [])
    def test_clean_text_passes(self):
        self.assertEqual(terms("फ्यूचर्स सूचकांक से ऊपर क्यों रहता है"), [])
        self.assertIn("साल", [finding["term"] for finding in h.vet_text("हर साल निवेश")])

    def test_selective_nukta_folding_preserves_retroflex_flaps(self):
        from hindi_vetting.core import norm
        self.assertEqual(norm("क़र्ज़"), norm("कर्ज़"))
        self.assertEqual(norm("ख़र्च"), norm("खर्च"))
        self.assertNotEqual(norm("ड़"), norm("ड"))
        self.assertNotEqual(norm("ढ़"), norm("ढ"))

    def test_hyphenated_parts_are_each_checked(self):
        for text in ("साल-दर-साल", "साल-भर", "कर्ज़-मुक्त", "ज़्यादा-से-ज़्यादा", "गैर-वित्तीय"):
            self.assertTrue(terms(text), text)

    def test_explicit_prefix_rules_match_only_listed_compounds(self):
        prefix = rule(
            "gair-sarkari",
            2,
            "replace",
            "गैर",
            match_type="prefix",
            forms={"गैर-सरकारी": "अशासकीय"},
            preferred="अशासकीय",
            examples=["गैर-सरकारी संस्था"],
            counterexamples=["गैर-बैंकिंग संस्था"],
        )
        register = {"rules": [prefix]}
        findings = h.vet_text("गैर-सरकारी संस्था", register)
        self.assertEqual(findings[0]["suggestion"], "अशासकीय")
        self.assertEqual(h.vet_text("गैर-बैंकिंग संस्था", register), [])

    def test_danda_is_punctuation_but_joiners_remain_inside_token(self):
        register = {"urdu_to_hindi": {"साल": "वर्ष"}, "exact_only": ["साल"]}
        self.assertEqual(len(h.vet_text("हर साल।", register)), 1)
        self.assertEqual(h.vet_text("साल\u200d", register), [])

    def test_longest_phrase_locks_ambiguous_word_and_handles_danda(self):
        phrase = rule(
            "kam-se-kam",
            2,
            "replace",
            "कम से कम",
            preferred="न्यूनतम",
            examples=["कम से कम पाँच वर्ष।"],
            counterexamples=["लागत कम करने के लिए।"],
        )
        ambiguous = rule(
            "bare-kam",
            3,
            "replace",
            "कम",
            preferred="अल्प",
            severity="warn",
            examples=["लागत कम है।"],
            counterexamples=[],
        )
        findings = h.vet_text("कम से कम पाँच वर्ष।", {"rules": [phrase, ambiguous]})
        self.assertEqual([finding["rule_id"] for finding in findings], ["kam-se-kam"])

    def test_preserve_rule_locks_span_before_lower_tiers(self):
        preserve = rule("preserve-gair-banking", 0, "preserve", "गैर-बैंकिंग")
        lower = rule("rewrite-gair-banking", 2, "replace", "गैर-बैंकिंग", preferred="बैंक-इतर")
        findings = h.vet_text("गैर-बैंकिंग संस्था", {"rules": [preserve, lower]})
        self.assertEqual(findings, [])

    def test_explicit_forms_keep_inflection_and_pos_aligned(self):
        buyer = rule(
            "buyer",
            1,
            "replace",
            "ख़रीदार",
            forms={"ख़रीदार": "क्रेता", "ख़रीदारों": "क्रेताओं"},
            preferred="क्रेता",
            examples=["ख़रीदारों ने वस्तुएँ खरीदीं।"],
            counterexamples=["ख़रीदारी बढ़ी।"],
        )
        register = {"rules": [buyer]}
        findings = h.vet_text("ख़रीदारों ने वस्तुएँ खरीदीं।", register)
        self.assertEqual(findings[0]["suggestion"], "क्रेताओं")
        self.assertEqual(h.vet_text("ख़रीदारी बढ़ी।", register), [])

    def test_domain_scoped_rules_require_matching_domain(self):
        scoped = rule(
            "preserve-label",
            0,
            "preserve",
            "गैर-बैंकिंग",
            domains=["finance_regulatory"],
        )
        lower = rule("rewrite-label", 2, "replace", "गैर-बैंकिंग", preferred="बैंक-इतर")
        register = {"rules": [scoped, lower]}
        self.assertEqual(len(h.vet_text("गैर-बैंकिंग संस्था", register)), 1)
        self.assertEqual(h.vet_text("गैर-बैंकिंग संस्था", register, domain="finance_regulatory"), [])

    def test_drafts_are_excluded_unless_requested(self):
        draft = rule("draft-word", 1, "replace", "उदाहरणशब्द", status="draft")
        register = {"rules": [draft]}
        self.assertEqual(h.vet_text("उदाहरणशब्द", register), [])
        findings = h.vet_text("उदाहरणशब्द", register, include_drafts=True)
        self.assertEqual(findings[0]["severity"], "info")

    def test_register_validation_checks_examples_and_cycles(self):
        first = rule("first", 1, "replace", "प्रथम", preferred="द्वितीय")
        second = rule("second", 1, "replace", "द्वितीय", preferred="प्रथम")
        errors, _warnings = validate_register_data({"rules": [first, second]})
        self.assertTrue(any("cycle" in error for error in errors))

    def test_register_validation_rejects_normalized_noop_and_bad_provenance(self):
        no_op = rule("same", 1, "replace", "दराज", preferred="दराज़")
        no_op["provenance"].pop("license")
        errors, _warnings = validate_register_data({"rules": [no_op]})
        self.assertTrue(any("identical after normalization" in error for error in errors))
        self.assertTrue(any("provenance.license" in error for error in errors))

    def test_register_validation_checks_examples_and_active_conflicts(self):
        source = rule(
            "tier-one-source",
            1,
            "replace",
            "दोष",
            preferred="त्रुटि",
            examples=["यह दोष है।"],
            counterexamples=["दोषरहित"],
        )
        producer = rule(
            "tier-two-producer",
            2,
            "replace",
            "खराब शब्द",
            preferred="दोष",
            examples=["यह खराब शब्द है।"],
        )
        errors, _warnings = validate_register_data({"rules": [source, producer]})
        self.assertTrue(any("emits active tier 1 error source" in error for error in errors))

    def test_register_validation_rejects_duplicate_match_keys(self):
        first = rule("first-key", 1, "replace", "शब्द", preferred="पद")
        second = rule("second-key", 1, "replace", "शब्द", preferred="वचन")
        errors, _warnings = validate_register_data({"rules": [first, second]})
        self.assertTrue(any("duplicate match key" in error for error in errors))

    def test_register_validation_checks_counterexamples_and_pos_warnings(self):
        candidate = rule(
            "candidate",
            1,
            "replace",
            "साल",
            preferred="वर्ष",
            examples=["हर साल निवेश"],
            counterexamples=["कई साल"],
            pos="noun",
            preferred_pos="adjective",
        )
        errors, warnings = validate_register_data({"rules": [candidate]})
        self.assertTrue(any("counterexample matches" in error for error in errors))
        self.assertTrue(any("POS differs" in warning for warning in warnings))

    def test_local_rule_with_matching_id_overrides_shared_rule(self):
        shared = rule("preserve-label", 0, "preserve", "गैर-बैंकिंग")
        local = rule("preserve-label", 0, "preserve", "गैर-बैंकिंग")
        local["domains"] = ["finance_regulatory"]
        merged = h.merge_local({"rules": [shared]}, {"rules": [local]})
        self.assertEqual(merged["rules"], [local])

    def test_draft_rules_in_shared_register_are_not_active_by_default(self):
        register = h.load_register()
        self.assertEqual(h.vet_text("कम जोखिम वाली परिसंपत्ति", register), [])
        draft_findings = h.vet_text("कम जोखिम वाली परिसंपत्ति", register, include_drafts=True)
        self.assertIn("ambiguous-kam", [finding["rule_id"] for finding in draft_findings])
        finding = next(item for item in draft_findings if item["rule_id"] == "ambiguous-kam")
        self.assertIn("एक सार्वभौमिक विकल्प नहीं", finding["suggestion"])

    def test_cli_keeps_learner_pending_words_as_non_failing_warnings(self):
        directory = Path(tempfile.mkdtemp())
        register = directory / "register.json"
        register.write_text(
            json.dumps({"urdu_to_hindi": {}, "stiff_academic": {}, "rules": []}),
            encoding="utf-8",
        )
        pending = directory / "hindi_register.pending.json"
        pending.write_text(
            json.dumps({
                "schema_version": 1,
                "rules": [],
                "words": {"शब्दनया": {"suggestion": "", "keep": False}},
            }),
            encoding="utf-8",
        )
        target = directory / "guide.hi.md"
        target.write_text("यह शब्दनया है।\n", encoding="utf-8")
        output = io.StringIO()
        with mock.patch("sys.argv", [
            "hindi-vet", "--register", str(register), "--pending-register", str(pending),
            "--json", str(target),
        ]), contextlib.redirect_stdout(output):
            with self.assertRaises(SystemExit) as exit_info:
                h.main()
        self.assertEqual(exit_info.exception.code, 0)
        report = json.loads(output.getvalue())
        self.assertEqual(report["errors"], 0)
        self.assertTrue(report["pending_warnings"][str(target)])

def found(text, **kwargs):
    return [(f["found"], f["suggestion"]) for f in h.vet_text(text, REG, **kwargs)]


class RegressionTests(unittest.TestCase):
    def test_keep_words_mask_whole_words_only(self):
        for text in ("गोदाम", "बीमार", "बीमारी", "ज़मानत", "ज़माना", "सौदागर", "बेसब्र", "स्टोकेस्टिक"):
            self.assertTrue(terms(text), text)
        self.assertEqual(terms("दाम और बीमा"), [])

    def test_derived_forms_get_their_own_suggestion(self):
        expected = {
            "कानूनों": "विधियों", "कारोबारों": "व्यापारों", "कारोबारियों": "व्यवसायियों",
            "किताबें": "पुस्तकें", "किताबी": "पुस्तकीय", "मौसमी": "ऋतुगत",
            "ख़रीदारों": "क्रेताओं", "ख़रीदारी": "क्रय",
            "ज़िम्मेदारी": "उत्तरदायित्व", "ज़िम्मेदारियों": "उत्तरदायित्वों",
        }
        for word, suggestion in expected.items():
            self.assertEqual([s for _, s in found(word)], [suggestion], word)

    def test_inflection_never_resolves_to_an_exact_only_word(self):
        self.assertEqual([s for _, s in found("पेशे")], ["व्यवसाय"])

    def test_tezi_se_phrase_is_separate_from_market_tezi(self):
        self.assertEqual([s for _, s in found("तेज़ी से")], ["तीव्रता से"])
        self.assertEqual([s for _, s in found("तेज़ी")], ["उछाल / तीव्र वृद्धि"])

    def test_drafts_only_add_findings(self):
        text = "तेज़ी से कम ज़िम्मेदारी वाले ख़रीदारों की गैर-बैंकिंग संस्था"
        default = found(text)
        with_drafts = found(text, include_drafts=True)
        for finding in default:
            self.assertIn(finding, with_drafts)
        draft = rule("draft-keep", 0, "preserve", "साल", status="draft")
        register = {"urdu_to_hindi": {"साल": "वर्ष"}, "rules": [draft]}
        self.assertEqual(len(h.vet_text("हर साल", register, include_drafts=True)), 1)

    def test_local_draft_cannot_replace_approved_rule(self):
        shared = rule("same-id", 2, "replace", "कम से कम")
        local = rule("same-id", 2, "replace", "कम से कम", status="draft")
        merged = h.merge_local({"rules": [shared]}, {"rules": [local]})
        self.assertIn(shared, merged["rules"])

    def test_register_edits_are_seen_without_restart(self):
        register = {"urdu_to_hindi": {"साल": "वर्ष"}}
        self.assertEqual(len(h.vet_text("साल", register)), 1)
        register["keep_as_is"] = ["साल"]
        self.assertEqual(h.vet_text("साल", register), [])

    def test_every_draft_rule_can_be_approved(self):
        register = json.loads(json.dumps(h.load_register()))
        for item in register["rules"]:
            item["status"] = "approved"
            if item["action"] == "replace":
                item["severity"] = "warn" if item["tier"] == 3 else "error"
        self.assertEqual(validate_register_data(register)[0], [])

    def test_missing_path_fails(self):
        for name in ("no-such-file.hi.md", '"\\340\\244\\250.hi.md"'):
            with mock.patch("sys.argv", ["hindi-vet", name]), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as exit_info:
                    h.main()
            self.assertEqual(exit_info.exception.code, 2)


class CompoundTests(unittest.TestCase):
    def test_peshi_is_not_a_profession(self):
        self.assertEqual(found("पेशी"), [])
        self.assertEqual([s for _, s in found("पेशे से")], ["व्यवसाय"])
        self.assertEqual([s for _, s in found("पेशों")], ["व्यवसायों"])

    def test_settled_gair_compounds_get_pure_hindi(self):
        expected = {"गैर-सरकारी": "अशासकीय", "गैर कानूनी": "अवैध", "गैरकानूनी": "अवैध",
                    "गैर-निष्पादित": "अनर्जक", "गैर-ज़रूरी": "अनावश्यक", "गैर-ज़िम्मेदार": "अनुत्तरदायी"}
        for text, suggestion in expected.items():
            self.assertEqual([s for _, s in found(text)], [suggestion], text)

    def test_gair_banking_is_allowed_as_written(self):
        for text in ("गैर-बैंकिंग वित्तीय कंपनी", "गैर बैंकिंग सेवा"):
            self.assertNotIn("पराए", [f["suggestion"] for f in h.vet_text(text, REG)])
            self.assertEqual([f for f in h.vet_text(text, REG) if "बैंकिंग" in f["found"] or f["found"] == "गैर"], [])


class LocalRegisterTests(unittest.TestCase):
    def test_local_keep_as_is_allows_word(self):
        self.assertIn("साल", [f["term"] for f in h.vet_text("हर साल", REG)])
        merged = h.merge_local(REG, {"keep_as_is": ["साल"]})
        self.assertNotIn("साल", [f["term"] for f in h.vet_text("हर साल", merged)])

    def test_local_extra_rule(self):
        merged = h.merge_local(REG, {"urdu_to_hindi": {"उदाहरणशब्द": "सुझाव"}})
        self.assertIn("उदाहरणशब्द", [f["term"] for f in h.vet_text("यह उदाहरणशब्द है", merged)])

    def test_shared_register_not_mutated(self):
        before = len(REG["keep_as_is"])
        h.merge_local(REG, {"keep_as_is": ["नया"]})
        self.assertEqual(len(REG["keep_as_is"]), before)


if __name__ == "__main__":
    unittest.main()
