import json
import subprocess
import sys
from pathlib import Path

from hindi_vetting import core, staging

ROOT = Path(__file__).resolve().parents[1]
BATCHES = ROOT / "staging/batches"


def real():
    return staging.load_rules(str(BATCHES))


def sense(sid, *pairs, when=None, **extra):
    return {"id": sid, "replace": [list(p) for p in pairs], "alternatives": [],
            "when": {"allow_gap_tokens": ["ही", "भी", "नहीं", "तो"], **(when or {})}, **extra}


def rules(*entries):
    return staging.Rules([{"lemma": lemma, "senses": list(senses), **extra} for lemma, senses, extra in entries])


def found(text, ruleset):
    return [(f["found"], f["suggestion"]) for f in staging.vet_text(text, ruleset)]


def test_longest_match_locks_span_across_entries():
    r = rules(("आम", [sense("आम.1", ("आम", "साधारण"))], {}), ("बजट", [sense("बजट.1", ("आम बजट", "सामान्य आय-व्ययक"))], {}))
    assert found("आम बजट आया", r) == [("आम बजट", "सामान्य आय-व्ययक")]


def test_gap_tokens_and_paired_inflection():
    r = rules(("क़ीमत", [sense("क.1", ("क़ीमत चुकाई", "मूल्य चुकाया"), ("क़ीमत चुकाते", "मूल्य चुकाते"))], {}))
    assert found("कीमत भी चुकाते हैं", r) == [("कीमत भी चुकाते", "मूल्य चुकाते")]


def test_phrase_conditions_blocks_and_punctuation():
    r = rules(("फ़ंड", [sense("f.1", ("फ़ंड", "निधि"), when={"not_next_any": ["हाउस"], "prev_any": ["म्यूचुअल"]})], {}))
    assert found("म्यूचुअल फ़ंड खरीदें", r) == [("फ़ंड", "निधि")]
    assert found("म्यूचुअल फ़ंड हाउस", r) == []


def test_fallback_lists_every_sense_but_not_for_homographs():
    senses = [sense("x.1", ("कदर", "इतना"), when={"prev_any": ["इस"]}), sense("x.2", ("कदर", "सम्मान"), when={"next_any": ["करें"]})]
    plain = staging.vet_text("कदर बड़ी चीज़ है", rules(("कदर", senses, {})))
    assert [(f["suggestion"], f["rule_id"]) for f in plain] == [("इतना / सम्मान", "x.1,x.2")]
    assert "choose by meaning" in plain[0]["advisories"][0]
    assert found("कदर बड़ी चीज़ है", rules(("कदर", senses, {"indic_homograph": True}))) == []


def test_inline_waivers():
    r = rules(("आम", [sense("आम.1", ("आम", "साधारण"))], {}))
    assert found("आम खाएँ <!-- hindi-ok: आम -->", r) == []
    assert found("<!-- hindi-ok: आम -->\nआम खाएँ", r) == []
    assert found("आम खाएँ <!-- hindi-ok: मद -->\nआम खाएँ", r) == [("आम", "साधारण")] * 2


def test_agreement_advisory():
    r = rules(("a", [sense("a.1", ("मकान", "घर"), agreement_check=True)], {}))
    assert any("agreement" in a for a in staging.vet_text("मकान", r)[0]["advisories"])


def test_indic_homographs_stay_silent():
    for text in ("मुझे जान लेना था कि दर क्या है", "घर में आम का पेड़ है", "वह धन के मद में चूर है"):
        assert [f for f in staging.vet_text(text, real()) if f["term"] in ("जान", "आम", "मद")] == []


def test_every_staged_example_and_counterexample():
    ruleset = real()
    for path in BATCHES.glob("*.json"):
        for entry in json.loads(path.read_text(encoding="utf-8")):
            for item in entry["senses"]:
                for text in item["examples"]:
                    assert any(item["id"] in f["rule_id"].split(",") for f in staging.vet_text(text, ruleset)), text
                for text in item["counterexamples"]:
                    assert not any(staging.matched_spans(item, list(staging._parts(text)))), text


def test_default_behaviour_is_untouched(tmp_path):
    sample = tmp_path / "a.hi.md"
    sample.write_text("आम बजट और ज्यादा खर्च\n", encoding="utf-8")
    register = core.load_register()
    assert not any(f.get("category") == "staged" for f in core.vet_text(sample.read_text(encoding="utf-8"), register))
    run = lambda *extra: subprocess.run([sys.executable, "-m", "hindi_vetting", str(sample), *extra],
                                        cwd=ROOT, capture_output=True, text=True)
    assert "staged" not in run().stdout.lower()
    staged = run("--staging-rules", str(BATCHES))
    assert staged.returncode == 0 and "STAGED RULES" in staged.stdout
    assert run("--staging-rules", str(tmp_path / "missing")).returncode == 2
