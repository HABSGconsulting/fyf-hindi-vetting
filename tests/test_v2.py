"""v2 unit tests: normalizer, forms, documents, policy, validator, command line, 1.x register."""
import copy
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hindi_vetting import core  # noqa: E402
from hindi_vetting.v2 import cli, document, jsonschema, legacy, paradigms, vet_text  # noqa: E402
from hindi_vetting.v2.data import (Data, canonical, ceiling, fingerprint, level_of, load_data, load_profile,  # noqa: E402
                                   read_json, schema)
from hindi_vetting.v2.matcher import AGREEMENT, CHOOSE, Checker  # noqa: E402
from hindi_vetting.v2.normalize import loose, strict  # noqa: E402
from hindi_vetting.v2.validate import validate  # noqa: E402

DATA, PURE = load_data(), load_profile("pure")
APPROVAL = {"status": "approved", "by": "test", "on": "2026-12-25", "gender_checked": True, "senses_checked": True}


def approved(data):
    """A copy of the data as if every entry had been signed off. Only tests do this."""
    entries = copy.deepcopy(data.entries)
    for entry in entries.values():
        entry["review"] = {**APPROVAL, "fingerprint": fingerprint(entry, data.targets)}
    return Data(entries, data.targets, data.names)


def found(text, checker=None, format="markdown"):
    return [f["found"] for f in vet_text(text, checker, format)]


class Normalize(unittest.TestCase):
    def test_same_word(self):
        for a, b in (("अन्त", "अंत"), ("सम्बन्ध", "संबंध"), ("पङ्क", "पंक"), ("पञ्च", "पंच"), ("दण्ड", "दंड"), ("महँगा", "महंगा"),
                     ("ज़्यादा", "ज्यादा"), ("क\u200dख", "कख"), ("क\u200cख", "कख"), ("क\u00adख", "कख"), ("\u095b", "ज\u093c")):
            self.assertEqual(loose(a), loose(b), (a, b))

    def test_different_words(self):
        for a, b in (("हंस", "हँस"), ("जन्म", "जंम"), ("अन्न", "अंन"), ("सड़क", "सडक"), ("पढ़", "पढ"), ("उन्हें", "उंहें")):
            self.assertNotEqual(loose(a), loose(b), (a, b))

    def test_strict_keeps_only_the_nukta(self):
        self.assertNotEqual(strict("ज़रा"), strict("जरा"))
        self.assertEqual(strict("इन्तज़ार"), strict("इंत\u200dज़ार"))


class Paradigms(unittest.TestCase):
    def test_forms(self):
        for lemma, paradigm, gender, wanted in (
            ("वादा", "m_marked", "m", "वादा वादे वादे वादों"), ("साल", "m_unmarked", "m", "साल साल साल सालों"),
            ("आदमी", "m_unmarked", "m", "आदमी आदमी आदमी आदमियों"), ("क्रेता", "m_unmarked_a", "m", "क्रेता क्रेता क्रेता क्रेताओं"),
            ("गलती", "f_i", "f", "गलती गलतियाँ गलती गलतियों"), ("विपणि", "f_i", "f", "विपणि विपणियाँ विपणि विपणियों"),
            ("दवाई", "f_i", "f", "दवाई दवाइयाँ दवाई दवाइयों"), ("चिड़िया", "f_ya", "f", "चिड़िया चिड़ियाँ चिड़िया चिड़ियों"),
            ("किताब", "f_unmarked", "f", "किताब किताबें किताब किताबों"), ("सज़ा", "f_unmarked", "f", "सज़ा सज़ाएँ सज़ा सज़ाओं"),
            ("चीज़", "f_unmarked", "f", "चीज़ चीज़ें चीज़ चीज़ों"), ("वस्तु", "f_unmarked", "f", "वस्तु वस्तुएँ वस्तु वस्तुओं"),
            ("आरज़ू", "u_shortening", "f", "आरज़ू आरज़ुएँ आरज़ू आरज़ुओं"), ("आलू", "u_shortening", "m", "आलू आलू आलू आलुओं"),
            ("महँगा", "adj_marked", None, "महँगा महँगे महँगी"), ("प्रायः", "invariable", None, "प्रायः"),
        ):
            self.assertEqual(" ".join(paradigms.forms(lemma, paradigm, gender).values()), wanted)

    def test_singular_only_and_override(self):
        self.assertEqual(set(paradigms.forms("बदला", "m_marked", "m", True).values()), {"बदला", "बदले"})
        self.assertNotIn("सज़ाएँ", paradigms.forms("सज़ा", "f_unmarked", "f", override={"pl_dir": None}).values())
        self.assertEqual(paradigms.forms("जान लेना", "invariable", override={"inf": "जान लेना"}), {"inf": "जान लेना"})

    def test_no_seed_form_is_a_listed_indic_word(self):
        listed = {loose(w) for line in (ROOT / "scripts/lexicon/data/indic_words.txt").read_text(encoding="utf-8").splitlines()
                  if line.startswith("inc:") for w in line[4:].split()}
        from hindi_vetting.v2.data import source_forms
        for entry in DATA.entries.values():
            if entry["origin"] != "indic" and not entry.get("strict_nukta"):
                self.assertFalse({loose(f) for f, _ in source_forms(entry)} & listed, entry["id"])


class Documents(unittest.TestCase):
    def test_offsets_give_back_the_source(self):
        text = "\ufeff# शीर्षक\r\n\r\n> - हर *साल* &#2360;ाल\r\n| साल | [साल](../साल) |\r\n"
        for f in vet_text(text):
            line = re.split(r"\r\n", text)[f["line"] - 1].lstrip("\ufeff")
            self.assertEqual(line[f["column"] - 1:f["end_column"] - 1], f["found"])
            self.assertEqual(text[f["start"]:f["end"]], f["found"])
        self.assertEqual(found(text), ["साल", "&#2360;ाल", "साल", "साल"])

    def test_phrases_join_only_where_a_reader_would(self):
        for text in ("शेयर बाज़ार", "शेयर\nबाज़ार", "शेयर\r\nबाज़ार", "**शेयर** बाज़ार", "<b>शेयर</b> बाज़ार", "शेयर-बाज़ार", "शेयर&nbsp;बाज़ार"):
            self.assertEqual(len(found(text)), 1, repr(text))
        for text in ("शेयर, बाज़ार", "शेयर\n\nबाज़ार", "शेयर। बाज़ार", "- शेयर\n- बाज़ार", "# शेयर\nबाज़ार", "| शेयर | बाज़ार |",
                     "<p>शेयर</p><p>बाज़ार</p>", "शेयर `x` बाज़ार"):
            self.assertEqual(len(found(text)), 2, repr(text))

    def test_code_inside_lists_and_quotes(self):
        self.assertEqual(found("1. पाठ\n\n   ```\n   साल\n   ```\n\n> ```\n> साल\n> ```\n\nठीक"), [])
        self.assertEqual(found("````\n```\nसाल\n```\n````\nहर साल"), ["साल"])

    def test_broken_input_hides_nothing_and_never_raises(self):
        for text in ("<!-- साल", "<b साल", "[साल](", "`साल", "{{ साल", "&साल;", "~~~\nसाल", "\ufeff---\nसाल", "---\nसाल\n---"):
            self.assertEqual(found(text), ["साल"], repr(text))
        for format in ("json", "yaml", "html"):
            for text in ('{"a": "साल', "\\", '"\\ud800"', "'", "a: |", "a: |\n", "[", "-", "- ", "a: \"\\", "", "\n", "<", "&#x110000;", "&#0;"):
                document.read(text, format)

    def test_yaml_lists_of_maps(self):
        text = "- id: a\n  translation: |\n    हर साल\n  other: साल\n- id: b\n  translation: >-\n    साल\n- साल: ठीक\n- {साल: ठीक, b: [साल, \"साल\"]}\n"
        self.assertEqual([f["line"] for f in vet_text(text, format="yaml")], [3, 4, 7, 9, 9])

    def test_yaml_value_with_markup(self):
        self.assertEqual(found('a: "<a title=\'साल\'>ठीक</a> [ठीक](/साल) साल"', format="yaml"), ["साल"])

    def test_front_matter_nesting_and_waivers(self):
        for block, lines in (
            ("tags:\n  - title: साल\n  - साल\n", [3]), ("cards:\n- title: साल\n  icon: साल\n- icon: साल\n  title: साल\n", [3, 6]),
            ("title:\n  - साल\nslug: साल\n", [3]), ("a: {slug: साल, title: साल}\n", [2]), ('"title": साल\nTITLE: साल\n', [2, 3]),
            ("title: साल # <!-- hindi-ok: साल -->\n", []), ("subtitle_from: साल\ntitles: साल\n", []), ("title: साल\n  साल\nurl: साल", [2, 3]),
            ("title: `साल` [ठीक](/साल) <b>साल</b>\n", [2]), ("title: ठीक <!--\n", []),
        ):
            with self.subTest(block):
                text = f"---\n{block.rstrip()}\n---\nठीक -->"
                self.assertEqual([f["line"] for f in vet_text(text)], lines)

    def test_toml_front_matter(self):
        for block, lines in (
            ("[[cards]]\ntitle = 'साल'\nslug = 'साल'\n", [3]), ("a = {slug = 'साल', title = 'साल'}", [2]), ("params.title = 'साल' # साल", [2]),
            ("title = \"\\u0938ाल \\\"साल\\\"\"", [2, 2]), ("title = 'साल", []), ("# title = 'साल'\nx = 1", []),
            ("title = \'\'\'\nसाल\'\'\'\nurl = \"\"\"साल\"\"\"", [3]), ("date = 2026-12-25\ntitle = 'साल'", [3]),
        ):
            with self.subTest(block):
                self.assertEqual([f["line"] for f in vet_text(f"+++\n{block}\n+++\nठीक")], lines)

    def test_a_title_does_not_join_the_body(self):
        self.assertEqual(found("---\ntitle: शेयर\n---\nबाज़ार"), ["शेयर", "बाज़ार"])

    def test_waiver_inside_code_waives_nothing(self):
        self.assertEqual(found("साल `<!-- hindi-ok: साल -->`"), ["साल"])

    def test_waiver_in_a_yaml_comment(self):
        self.assertEqual([f["line"] for f in vet_text("# <!-- hindi-ok: साल -->\na: साल\nb: साल\n", format="yaml")], [3])


class Matching(unittest.TestCase):
    def test_context_does_not_cross_punctuation(self):
        self.assertEqual(found("साल, का पेड़"), ["साल"])

    def test_gap_words(self):
        self.assertEqual(vet_text("शुल्क कम ही करें")[0]["suggestion"], "घटाएँ ही")
        self.assertEqual(vet_text("शुल्क कम नहीं हुआ")[0]["suggestion"], "नहीं घटा")

    def test_two_senses(self):
        self.assertEqual(vet_text("वह ज़मानत पर रिहा हुआ")[0]["senses"], ["bail"])
        self.assertEqual(vet_text("ऋण की ज़मानत")[0]["senses"], ["security"])

    def test_no_trigger_offers_every_sense(self):
        entry = {"id": "x", "kind": "word", "lemma": "ठप", "origin": "persian", "paradigm": "invariable", "review": {"status": "unreviewed"},
                 "senses": [{"id": "a", "pos": "adjective", "meaning": "one", "to": ["अल्प"], "after": ["मेला"]},
                            {"id": "b", "pos": "adjective", "meaning": "two", "to": ["तीव्र"], "after": ["खेल"]}]}
        finding = Checker(Data({"x": entry}, DATA.targets, []), PURE).check("ठप पड़ा")[0]
        self.assertEqual((finding["suggestion"], finding["advisories"]), ("अल्प / तीव्र", [CHOOSE]))

    def test_oblique_before_a_postposition(self):
        checker = Checker(Data({"x": {**DATA.entries["tariqa"], "id": "x", "senses": [{"id": "a", "pos": "noun", "meaning": "way", "to": ["विधि"]}]}},
                               DATA.targets, []), PURE)
        self.assertEqual(checker.check("सरल तरीक़े से")[0]["suggestion"], "विधि")
        self.assertEqual(checker.check("सरल तरीक़े हैं")[0]["suggestion"], "विधियाँ")

    def test_english_plural(self):
        self.assertEqual([f["suggestion"] for f in vet_text("कई कंपनीज़ में, कंपनीज ने")], ["समवायों (Company)", "समवायों"])
        self.assertEqual(found("फंड्सा कंपनीज़ एक्ट"), [])

    def test_agreement_needs_a_change_of_gender(self):
        self.assertIn(AGREEMENT, vet_text("मेरा इंतज़ार")[0]["advisories"])
        self.assertNotIn(AGREEMENT, vet_text("मेरा वादा")[0]["advisories"])

    def test_library_and_command_line_agree(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.hi.md"
            path.write_text("हर साल **शेयर बाज़ार** में\r\nकिताब", encoding="utf-8")
            code, out, _ = run("--json", str(path))
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["files"][str(path)], vet_text("हर साल **शेयर बाज़ार** में\r\nकिताब"))


    def test_sajana_is_not_saza(self):
        self.assertEqual(found("परिणामों को क्रम से सजाएँ।"), [])
        self.assertEqual(found("सज़ाओं और सजा में"), ["सज़ाओं", "सजा"])

    def test_own_name_is_kept(self):
        self.assertEqual(found("फ़ंड योर फ्रीडम का फ़ंड"), ["फ़ंड"])


class Policy(unittest.TestCase):
    def test_no_seed_entry_is_approved_or_an_error(self):
        for entry in DATA.entries.values():
            self.assertEqual(entry["review"]["status"], "unreviewed", entry["id"])
            self.assertNotIn("by", entry["review"], entry["id"])
            self.assertNotEqual(level_of(entry, PURE).level, "error", entry["id"])

    def test_ceiling_holds_against_any_profile(self):
        loud = {"id": "loud", "description": "x", "rules": [], "default_level": "error",
                "overrides": {i: {"level": "error", "because": "x"} for i in DATA.entries}}
        signed = approved(DATA)
        for entry_id, entry in DATA.entries.items():
            self.assertEqual(level_of(entry, loud).level, "warning")
            free = len(entry["senses"]) == 1 and not entry.get("protected_senses")
            self.assertEqual(level_of(signed.entries[entry_id], loud).level, "error" if free else "warning")

    def test_a_partial_review_is_not_enough(self):
        for missing in ("gender_checked", "senses_checked"):
            self.assertEqual(ceiling({**DATA.entries["kitab"], "review": {**APPROVAL, missing: False}})[0], "warning")

    def test_facts_hold_no_policy(self):
        text = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "data").rglob("*.json"))
        for key in ("level", "severity", "seen_in", "hits"):
            self.assertNotIn(f'"{key}"', text)


class Validator(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        shutil.copytree(ROOT / "data", self.root / "data")
        shutil.copytree(ROOT / "profiles", self.root / "profiles")

    def problems(self):
        return "\n".join(validate(self.root / "data", self.root / "profiles"))

    def edit(self, name, change, folder="data/entries"):
        path = self.root / folder / (f"{name[0]}/{name}.json" if folder == "data/entries" else f"{name}.json")
        value = read_json(path)
        change(value)
        path.write_text(canonical(value), encoding="utf-8")

    def refuses(self, name, change, message, folder="data/entries"):
        self.edit(name, change, folder)
        self.assertRegex(self.problems(), message)

    def test_shipped_data_is_valid(self):
        self.assertEqual(validate(), [])

    def test_private_or_unknown_keys(self):
        self.refuses("kitab", lambda e: e.update(seen_in=["a"]), "unexpected key 'seen_in'")

    def test_level_in_an_entry(self):
        self.refuses("kitab", lambda e: e.update(level="error"), "unexpected key 'level'")

    def test_long_gloss(self):
        self.refuses("kitab", lambda e: e["senses"][0].update(meaning="x" * 61), "longer than 60")

    def test_private_path_in_text(self):
        self.refuses("kitab", lambda e: e["counterexamples"].append("content/a.hi.md"), "looks like a path")

    def test_unreviewed_error(self):
        self.refuses("pure", lambda p: p["overrides"].update(kitab={"level": "error", "because": "x"}), "kitab may be at most warning", "profiles")

    def approve(self, name):
        targets = read_json(self.root / "data/targets.json")
        self.edit(name, lambda e: e.update(review={**APPROVAL, "fingerprint": fingerprint(e, targets)}))

    def test_homograph_and_multi_sense_error(self):
        for name in ("saal", "zamanat"):
            self.approve(name)
        self.assertEqual(self.problems(), "")
        self.edit("pure", lambda p: p["overrides"].update({n: {"level": "error", "because": "x"} for n in ("saal", "zamanat")}), "profiles")
        self.assertRegex(self.problems(), "saal may be at most warning: it is a homograph")
        self.assertRegex(self.problems(), "zamanat may be at most warning: it has several senses")

    def test_editing_an_approved_entry_voids_the_approval(self):
        self.approve("kitab")
        self.assertEqual(self.problems(), "")
        self.refuses("kitab", lambda e: e["senses"][0].update(meaning="novel"), "review it again")

    def test_shared_form(self):
        self.refuses("kitab", lambda e: e.update(variants=["वजहों"]), "form 'वजहों' also belongs to kitab")

    def test_chandrabindu_pair(self):
        self.refuses("kitab", lambda e: e.update(variants=["हंस"]), "only the chandrabindu")

    def test_cascade(self):
        self.edit("targets", lambda t: t.update({"नई किताब": {"paradigm": "f_unmarked", "gender": "f"}}), "data")
        self.refuses("vada", lambda e: e["senses"][0]["to"].append("नई किताब"), "which kitab flags")

    def test_doubled_word_and_postposition(self):
        self.edit("targets", lambda t: t.update({"के होते हुए भी": {"paradigm": "invariable"}}), "data")
        self.refuses("bavajood", lambda e: e["senses"][0]["to"].insert(0, "के होते हुए भी"), "adds a postposition")
        self.assertRegex(self.problems(), "doubles a word")

    def test_examples(self):
        self.refuses("kitab", lambda e: e["examples"].append({"text": "मेज़ नई है।", "sense": "book"}), "example does not match")
        self.refuses("kitab", lambda e: e["counterexamples"].append("किताबें पढ़ें।"), "counterexample matches")

    def test_sense_without_example(self):
        self.refuses("ilaj", lambda e: e["examples"].pop(), "sense 'remedy' has no example")

    def test_gloss_rules_stay_apart(self):
        self.refuses("bandook", lambda e: e["english_gloss"].update(rule="english_term"), "does not fit origin")

    def test_paradigm_must_fit(self):
        self.refuses("kitab", lambda e: e.update(paradigm="f_i"), "does not end as f_i")
        self.refuses("galti", lambda e: e.update(gender="m"), "needs gender f")

    def test_layout_and_file_name(self):
        path = self.root / "data/entries/k/kitab.json"
        path.write_text(json.dumps(read_json(path)), encoding="utf-8")
        self.assertRegex(self.problems(), "canonical layout")
        path.rename(path.with_name("book.json"))
        self.assertRegex(self.problems(), "file name must be the id")

    def test_form_left_out(self):
        self.edit("kitab", lambda e: e.update(forms_override={"pl_obl": None}))
        self.assertEqual(self.problems(), "")
        self.refuses("kitab", lambda e: e.update(forms_override={"pl_obl": 1}), "expected string or null")

    def test_unsupported_schema_keyword_is_loud(self):
        with self.assertRaises(ValueError):
            jsonschema.check("a", {"format": "date"})
        for kind in ("entry", "target", "protected_names", "profile"):
            schema(kind)


def run(*args, local=None):
    out, err = io.StringIO(), io.StringIO()
    with tempfile.TemporaryDirectory() as folder, redirect_stdout(out), redirect_stderr(err):
        if local is not None:
            path = Path(folder) / "local.json"
            path.write_text(local if isinstance(local, str) else json.dumps(local, ensure_ascii=False), encoding="utf-8")
            args = ("--local-config", str(path), *args)
        try:
            cli.main(list(args))
            code = 0
        except SystemExit as stop:
            code = stop.code or 0
    return code, out.getvalue(), err.getvalue()


class CommandLine(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.page = str(Path(folder.name) / "a.hi.md")
        Path(self.page).write_text("हर साल किताब", encoding="utf-8")

    def test_version(self):
        self.assertRegex(run("--version")[1], r"^hindi-vet-v2 2\.0\.0")

    def test_missing_path(self):
        self.assertEqual(run("no-such-file")[0], 2)

    def test_warnings_pass(self):
        code, out, _ = run(self.page)
        self.assertEqual(code, 0)
        self.assertIn("a.hi.md:1:4 warning [loanword] 'साल' -> 'वर्ष'", out)

    def test_explain(self):
        _, out, _ = run("--explain", "सालों")
        self.assertIn("rule 5 of profile pure: warning", out)
        self.assertIn("level: warning", out)
        self.assertIn("no entry", run("--explain", "नदी")[1])
        self.assertIn("only with its nukta", run("--explain", "तेज")[1])
        self.assertIn("protected institution", run("--explain", "भारतीय रिजर्व बैंक")[1])
        self.assertIn("local configuration: info", run("--explain", "साल", local={"levels": {"saal": "info"}})[1])

    def test_local_overrides_work_and_are_shown(self):
        code, out, err = run("--json", self.page, local={"levels": {"साल": "info"}, "keep_as_is": ["किताब"]})
        findings = next(iter(json.loads(out)["files"].values()))
        self.assertEqual((code, [(f["found"], f["level"]) for f in findings]), (0, [("साल", "info")]))
        self.assertIn("LOCAL OVERRIDE: साल (saal): warning -> info", err)
        self.assertIn("LOCAL OVERRIDE: किताब: kept as it is", err)

    def test_wrong_local_configuration_exits_2(self):
        for local, message in (
            ({"keep_as_iss": []}, "unknown key 'keep_as_iss'"), ({"keep_as_is": "साल"}, "must be a list"), ({"keep_as_is": [1]}, "must be a list"),
            ({"levels": []}, "must be an object"), ({"levels": {"saaal": "off"}}, "no entry is called"), ({"levels": {"saal": "quiet"}}, "has level"),
            ({"levels": {"saal": "error"}}, "can only lower it"), ({"levels": {"saal": True}}, "has level"), ({"levels": {"saal": ["off"]}}, "has level"),
            ({"urdu_to_hindi": {}}, "1.x key"), ("[]", "expected an object"), ("{", "cannot be read"), ('{"levels": {}, "levels": {}}', "given twice"),
        ):
            code, _, err = run(self.page, local=local)
            self.assertEqual(code, 2, local)
            self.assertIn(message, err)

    def test_extra_front_matter_fields(self):
        Path(self.page).write_text("---\nhero_text: हर साल\nslug: साल\n---\nठीक", encoding="utf-8")
        self.assertEqual(run("--json", self.page)[1].count('"found"'), 0)
        code, out, err = run("--json", self.page, local={"extra_front_matter_fields": ["Hero_Text"]})
        findings = next(iter(json.loads(out)["files"].values()))
        self.assertEqual((code, [(f["line"], f["found"]) for f in findings]), (0, [(2, "साल")]))
        self.assertIn("front matter: 'Hero_Text' is read too", err)
        for bad in ("hero", [1], [""], ["  "], {"a": 1}, None):
            code, _, err = run(self.page, local={"extra_front_matter_fields": bad})
            self.assertEqual(code, 2, bad)
            self.assertIn("must be a list of non-empty strings", err)

    def test_error_to_warning(self):
        """Lowering an approved error is allowed; the exit status follows it."""
        from hindi_vetting.v2.config import load_local
        data = approved(DATA)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "l.json"
            path.write_text('{"levels": {"kitab": "warn"}}', encoding="utf-8")
            levels, keep, notes, _ = load_local(path, data, PURE)
        self.assertEqual(notes, ["किताब (kitab): error -> warning"])
        self.assertEqual(Checker(data, PURE).check("किताब")[0]["level"], "error")
        self.assertEqual(Checker(data, PURE, levels, keep).check("किताब")[0]["level"], "warning")

    def test_bad_profile_exits_2(self):
        self.assertEqual(run("--profile", "nope", self.page)[0], 2)

    def test_module_entry_point(self):
        done = subprocess.run([sys.executable, "-m", "hindi_vetting.v2", "--validate"], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual((done.returncode, done.stderr), (0, ""))


class Converted(unittest.TestCase):
    def test_data_is_what_the_sources_give_whatever_the_hash_seed(self):
        for seed in ("1", "2"):
            done = subprocess.run([sys.executable, str(ROOT / "scripts/v2/convert_v1_to_v2.py"), "--check"], cwd=ROOT,
                                  capture_output=True, text=True, env={**os.environ, "PYTHONHASHSEED": seed})
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_every_converted_entry_is_unreviewed_and_capped(self):
        converted = [e for e in DATA.entries.values() if "converted" in e["review"].get("flags", ())]
        self.assertGreater(len(converted), 2000)
        for entry in converted:
            self.assertEqual(entry["review"]["status"], "unreviewed", entry["id"])
            self.assertIn(level_of(entry, PURE).level, ("off", "warning"), entry["id"])

    def test_advice_and_earlier_context(self):
        finding = vet_text("के बजाय")[0]
        self.assertEqual(finding["suggestion"], "")
        self.assertIn("के स्थान पर", " ".join(finding["advisories"]))
        self.assertEqual(vet_text("पुलिस ने मौक़े पर जाँच की")[0]["suggestion"], "घटनास्थल पर")


class Attributes(unittest.TestCase):
    def test_reader_visible_attributes_only(self):
        source = '<p alt="एक" title="दो" data-hi=\'तीन\' class="चार" aria-label="पाँच&amp;छह">सात</p>'
        page = document.read(source, "html")
        self.assertEqual([t.text for t in page.tokens], ["सात", "एक", "तीन", "पाँच", "छह"])
        for token in page.tokens:
            self.assertEqual(source[token.start:token.end], token.text)


class Legacy(unittest.TestCase):
    def test_same_bytes_every_time(self):
        backwards = Data(dict(reversed(DATA.entries.items())), DATA.targets, DATA.names)
        self.assertEqual(legacy.render(DATA, PURE), legacy.render(backwards, PURE))

    def test_unreviewed_data_gives_drafts_only(self):
        register, _ = legacy.compile_register(DATA, PURE)
        self.assertEqual(core.validate_register_data(register), ([], []))
        self.assertEqual(register["urdu_to_hindi"], {})
        self.assertEqual({r["status"] for r in register["rules"]}, {"draft"})
        self.assertEqual(core.vet_text("हर साल", register), [])
        self.assertEqual([f["found"] for f in core.vet_text("हर साल", register, include_drafts=True)], ["साल"])

    def test_approved_data_works_in_the_1x_checker(self):
        register, skipped = legacy.compile_register(approved(DATA), PURE)
        self.assertEqual(core.validate_register_data(register)[0], [])
        findings = core.vet_text("कई किताबें, सालों, चाँदी, साला, साल का पेड़, जामा मस्जिद, तेज, मगर ने", register)
        self.assertEqual([(f["found"], f["suggestion"], f["severity"]) for f in findings],
                         [("किताबें", "पुस्तकें", "error"), ("सालों", "वर्षों", "warn")])
        self.assertIn("tez", skipped)
        self.assertNotIn("kitab", skipped)


if __name__ == "__main__":
    unittest.main()
