import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent))

import hindi_vetting  # noqa: E402
from hv2 import engine  # noqa: E402

ENTRIES = engine.load(ROOT / "entries.sample.json")
COMPILED = engine.compile_index(ENTRIES)


def run(text, compiled=COMPILED):
    return engine.check(text, compiled)


def found(text):
    return [f["found"] for f in run(text)]


class PrototypeTests(unittest.TestCase):
    def test_sample_is_valid(self):
        self.assertEqual(engine.validate(ENTRIES), [])

    def test_real_plurals_are_matched(self):
        self.assertEqual(found("कई गलतियाँ और गलतियों से"), ["गलतियाँ", "गलतियों"])
        self.assertEqual(found("सालों के वादे"), ["सालों", "वादे"])

    def test_look_alikes_are_not_matched(self):
        for text in ("उसका साला", "मेरी साली", "चाँदी का भाव", "कश्मीर की वादी", "जाम लगा है"):
            self.assertEqual(found(text), [], text)

    def test_protected_names(self):
        self.assertEqual(found("जामा मस्जिद और साल का पेड़"), [])

    def test_suggestion_is_inflected(self):
        self.assertEqual(run("वादों")[0]["suggestions"], ["वचनों"])
        self.assertEqual(run("गलतियों")[0]["suggestions"], ["भूलों"])

    def test_gender_change_is_reported_and_never_auto_fixed(self):
        finding = run("मेरा इंतज़ार")[0]
        self.assertFalse(finding["safe_to_auto_fix"])
        self.assertTrue(finding["agreement"])
        self.assertTrue(run("हर साल")[0]["safe_to_auto_fix"])

    def test_context_picks_a_sense(self):
        self.assertEqual(run("घाव का इलाज")[0]["suggestions"], ["उपचार"])
        self.assertEqual(run("इस समस्या का इलाज")[0]["suggestions"], ["निवारण"])
        self.assertEqual(len(run("इलाज")[0]["senses"]), 2)

    def test_spelling_variants(self):
        for text in ("इन्तज़ार", "इंतजार", "इंत\u200dज़ार", "इंत\u00adज़ार", "चांद", "चाँद"):
            self.assertEqual(len(run(text)), 1, repr(text))

    def test_not_prose_is_skipped(self):
        for text in ("\ufeff---\ntitle: साल\n---\nठीक", "```\nसाल\n```", "`साल`", "<!-- साल -->",
                     "[क](../साल/a.md)", "https://a.in/साल", '<div class="साल">ठीक</div>',
                     "साल <!-- hindi-ok: साल -->", "<!-- hindi-ok: साल -->\nसाल"):
            self.assertEqual(found(text), [], repr(text))

    def test_unclosed_front_matter_is_still_checked(self):
        self.assertEqual(found("---\nसाल"), ["साल"])

    def test_position_points_into_the_original(self):
        text = "यहाँ हर साल"
        finding = run(text)[0]
        self.assertEqual(text[finding["column"] - 1:finding["end_column"] - 1], "साल")

    def test_profile_lets_a_user_change_levels_and_allow_words(self):
        strict = engine.compile_index(ENTRIES, {"levels": {"saal": "warning"}, "allow": ["वादा"]})
        self.assertEqual([(f["found"], f["level"]) for f in run("साल वादा", strict)], [("साल", "warning")])

    def test_validator_refuses_a_multi_sense_error(self):
        bad = [{**ENTRIES[-1], "level": "error"}]
        self.assertTrue(any("cannot be an error" in e for e in engine.validate(bad)))

    def test_generated_register_works_with_the_1x_matcher(self):
        legacy = engine.export_legacy(ENTRIES)
        terms = [f["found"] for f in hindi_vetting.vet_text("हर साल गलतियों से, साला", legacy)]
        self.assertEqual(terms, ["साल", "गलतियों"])


if __name__ == "__main__":
    unittest.main()
