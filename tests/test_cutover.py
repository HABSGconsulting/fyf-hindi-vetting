"""v1.10 cutover: register errors unchanged, promoted lexicon entries warn only.

unittest based, because CI runs `python -m unittest discover`.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "tests/data"
sys.path.insert(0, str(ROOT / "scripts/lexicon"))

import promote  # noqa: E402
from common import word_list  # noqa: E402
from validate_batch import validate  # noqa: E402

from hindi_vetting import engine  # noqa: E402


def run(*args):
    done = subprocess.run([sys.executable, "-B", "-m", "hindi_vetting", *args], capture_output=True, text=True, cwd=ROOT)
    return done.returncode, done.stdout


def findings(*args):
    code, out = run("--json", *args)
    data = json.loads(out)
    return code, data["errors"], [item for items in data["files"].values() for item in items]


def entry(lemma, source, target):
    return {"lemma": lemma, "status": "approved", "senses": [{
        "id": f"{lemma}.1", "when": {}, "replace": [[source, target]], "alternatives": [],
        "examples": [f"{source} देखें।"], "counterexamples": []}]}


class Cutover(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)

    def text(self, body):
        path = self.tmp / "page.hi.md"
        path.write_text(body, encoding="utf-8")
        return str(path)

    def lexicon(self, **waves):
        out = self.tmp / "lexicon"
        out.mkdir(exist_ok=True)
        for wave, entries in waves.items():
            (out / f"wave_{wave}.json").write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")
        return str(out)

    def test_every_wave_warns_and_passes(self):
        lexicon = self.lexicon(a=[entry("पेड़", "पेड़", "वृक्ष")], b=[entry("पत्ता", "पत्ता", "पर्ण")],
                               c=[entry("नाव", "नाव", "नौका")])
        code, errors, found = findings("--lexicon", lexicon, self.text("पेड़ और पत्ता और नाव।\n"))
        self.assertEqual((code, errors), (0, 0))
        self.assertEqual([(f["wave"], f["severity"]) for f in found], [("A", "warning"), ("B", "warning"), ("C", "warning")])

    def test_register_error_is_kept_and_not_doubled(self):
        lexicon = self.lexicon(a=[entry("साल", "साल", "बरस")])
        code, errors, found = findings("--lexicon", lexicon, self.text("हर साल निवेश\n"))
        self.assertEqual(code, 1)
        self.assertEqual([(f["found"], f["severity"]) for f in found if f["found"] == "साल"], [("साल", "error")])

    def test_no_lexicon_matches_1_9(self):
        golden = json.loads((DATA / "v190_findings.json").read_text(encoding="utf-8"))
        lexicon = self.lexicon(a=[entry("निवेश", "निवेश", "धन-नियोजन")])
        _code, _errors, found = findings("--no-lexicon", "--lexicon", lexicon, str(DATA / "parity.hi.md"))
        self.assertEqual(found, golden)

    def test_default_run_keeps_every_1_9_finding(self):
        golden = json.loads((DATA / "v190_findings.json").read_text(encoding="utf-8"))
        _code, _errors, found = findings(str(DATA / "parity.hi.md"))
        self.assertEqual([f for f in found if f.get("category") != "lexicon"], golden)

    def test_local_keep_word_is_left_alone(self):
        lexicon = self.lexicon(a=[entry("पेड़", "पेड़", "वृक्ष")])
        local = self.tmp / "local.json"
        local.write_text(json.dumps({"keep_as_is": ["पेड़"]}, ensure_ascii=False), encoding="utf-8")
        _code, _errors, found = findings("--lexicon", lexicon, "--local-register", str(local), self.text("पेड़।\n"))
        self.assertEqual(found, [])

    def test_market_bracket_at_first_mention(self):
        found = engine.vet_text("बाज़ार गिरा।\nबाज़ार उठा।", engine.load_rules(str(ROOT / "staging/batches")))
        self.assertEqual([f["suggestion"] for f in found if f["term"] == "बाज़ार"], ["विपणि (Market)", "विपणि"])

    def test_la_prefix_words_are_blocked(self):
        loan = {word: ("ar", "test") for word in word_list("loan_words.txt")}
        self.assertIn(engine.folded("लापता"), loan)
        errors = validate({"t.json": [entry("गुम", "गुम", "लापता")]}, loan, {})
        self.assertTrue([e for e in errors if "loanword" in e], errors)

    def approvals(self, *rows):
        path = self.tmp / "approvals.tsv"
        path.write_text("\n".join(["\t".join(promote.COLUMNS), *["\t".join(r) for r in rows]]) + "\n", encoding="utf-8")
        return path

    def rows(self, decision):
        lines = (ROOT / "staging/approvals.tsv").read_text(encoding="utf-8").splitlines()
        return [line.split("\t") for line in lines if line.startswith(decision + "\t")]

    def test_packaged_names_match_the_staging_list(self):
        self.assertEqual((engine.LEXICON / engine.NAMES).read_text(encoding="utf-8"),
                         (ROOT / "staging" / engine.NAMES).read_text(encoding="utf-8"))

    def test_shipped_lexicon_is_exactly_the_approved_rows(self):
        waves, errors = promote.build(promote.approved(ROOT / "staging/approvals.tsv"))
        self.assertEqual(errors, [])
        for wave, entries in waves.items():
            shipped = json.loads((engine.LEXICON / f"wave_{wave.lower()}.json").read_text(encoding="utf-8"))
            self.assertEqual(shipped, entries, f"wave {wave}: run scripts/lexicon/promote.py")
        self.assertTrue(waves["A"])
        self.assertEqual(waves["B"] + waves["C"], [])

    def test_promotion_round_trip(self):
        row = self.rows("approve")[0]
        out = self.tmp / "out"
        self.assertEqual(promote.main(["--approvals", str(self.approvals(["approve", *row[1:]])), "--out", str(out)]), 0)
        promoted = json.loads((out / "wave_a.json").read_text(encoding="utf-8"))
        self.assertEqual([e["lemma"] for e in promoted], [row[2]])
        source = promoted[0]["senses"][0]["examples"][0]
        bare = self.tmp / "register.json"  # the real register already flags many of these words
        bare.write_text("{}", encoding="utf-8")
        code, errors, found = findings("--register", str(bare), "--lexicon", str(out), self.text(source + "\n"))
        self.assertTrue([f for f in found if f.get("wave") == "A"])
        self.assertEqual((code, errors), (0, 0))

    def test_promotion_refuses_stale_and_unreviewed(self):
        row = self.rows("approve")[0]
        out = self.tmp / "out"
        stale = ["approve", *row[1:4], "000000000000", row[5]]
        self.assertEqual(promote.main(["--approvals", str(self.approvals(stale)), "--out", str(out)]), 1)
        (batch, lemma), draft = next(item for item in promote.drafts().items()
                                     if promote.refusals(item[1], "B") == ["needs_review"])
        unreviewed = ["approve", "B", lemma, batch, promote.fingerprint(draft), "-"]
        self.assertEqual(promote.main(["--approvals", str(self.approvals(unreviewed)), "--out", str(out)]), 1)
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
