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
    assert any("agreement" in a for a in staging.vet_text("मेरा मकान", r)[0]["advisories"])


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


def test_agreement_warning_needs_an_agreeing_neighbour():
    r = rules(("a", [sense("a.1", ("फंड", "निधि"), agreement_check=True)], {}))
    warned = lambda text: any(staging.AGREEMENT in f["advisories"] for f in staging.vet_text(text, r))
    assert warned("मेरा फंड गिरा")
    assert warned("फंड बहुत अच्छा है")
    assert not warned("फंड खरीदें")
    assert not warned("मेरा नाम और पता तथा फंड")  # more than three tokens away
    assert not warned("यह उसका। फंड")  # across punctuation
    twice = staging.vet_text("मेरा फंड गिरा\nमेरा फंड गिरा", r)
    assert [staging.AGREEMENT in f["advisories"] for f in twice] == [True, False]


def test_english_term_is_bracketed_only_at_first_mention():
    r = rules(("a", [sense("a.1", ("फंड", "निधि (Fund)"))], {}))
    assert [s for _, s in found("फंड लें\nफंड रखें", r)] == ["निधि (Fund)", "निधि"]


def test_statutory_names_are_not_translated():
    for text in ("भारतीय रिज़र्व बैंक ने कहा", "सेंट्रल केवाईसी रिकॉर्ड्स रजिस्ट्री देखें"):
        assert staging.vet_text(text, real()) == []


def test_ruled_wording():
    def first(text):
        return {f["found"]: f["suggestion"] for f in staging.vet_text(text, real())}
    assert first("बाज़ार में")["बाज़ार"] == "विपणि (Market)"
    assert "शाक का हाट" in first("सब्ज़ी का बाज़ार").values()
    assert first("निवेश पर वापसी")["निवेश पर वापसी"] == "निवेश पर प्रतिफल (Return)"
    assert first("धन वापस नहीं मिलेगा")["वापस नहीं मिलेगा"] == "पुनः मिलेगा"
    assert first("टी-बिल लें")["टी-बिल"] == "राजकोष विपत्र (T-Bill)"
    assert first("वह दूरभाष नहीं, फ़ोन करता है")["फ़ोन करता"] == "दूरभाष पर बात करता"
    assert not first("चाय और हज़ार रुपये").get("चाय")
    assert first("केवल मापदंड बदला")["बदला"] == "परिवर्तित हुआ"
    assert first("उसने बदला लेने की ठानी")["बदला"] == "प्रतिशोध"
    assert "में परिवर्तन" not in first("दायरे में बदल देती है").values()


def test_agreement_follows_hindi_grammar():
    warned = lambda text, word: any(staging.AGREEMENT in f["advisories"] for f in staging.vet_text(text, real())
                                    if f["term"] == word)
    assert not warned("विपणि", "बाज़ार")
    assert not warned("बाज़ार के उतार-चढ़ाव", "बाज़ार")
    assert not warned("कि बाज़ार के अनुरूप", "बाज़ार")
    assert not warned("इसके बाद बाज़ार में", "बाज़ार")
    for text in ("लंबी अवधि के ऋण बाज़ार", "बड़ा बाज़ार", "देश का बाज़ार", "बाज़ार गिरा"):
        assert warned(text, "बाज़ार"), text
    assert warned("मूलधन की वापसी", "वापसी")


def test_cleanup_rulings():
    def first(text):
        return {f["found"]: f["suggestion"] for f in staging.vet_text(text, real())}
    assert first("विवरण पर वापसी")["पर वापसी"] == "पर लौटना"
    assert first("निकाले गए धन (वापसी) को")["वापसी"] == "निकासी"
    assert first("आँकड़ा कैसे बदला")["बदला"] == "परिवर्तित हुआ"
    assert first("बैंक ने दर को बदला")["बदला"] == "परिवर्तित किया"
    assert first("रूप में बदलना")["बदलना"] == "परिवर्तित करना"
    assert first("बैंक ने नियम नहीं बदलते")["बदलते"] == "परिवर्तित करते"
    assert " / " in first("उत्पादन नहीं बदलता")["बदलता"]
    assert first("धन वापस लौटता है")["वापस लौटता"] == "लौटता"
    assert first("तरलता वापस लेना है")["तरलता वापस लेना"] == "तरलता निकालना"
    assert first("वापस कहीं")["वापस"] == "पुनः"
    assert first("कई बदलावों पर")["बदलावों"] == "परिवर्तनों"
    assert first("नई कमीज़ लें")["कमीज़"] == "ऊपरी वस्त्र (Shirt)"


def test_compound_noun_takes_no_agreement_warning():
    warned = lambda text: any(staging.AGREEMENT in f["advisories"] for f in staging.vet_text(text, real())
                              if f["term"] == "बाज़ार")
    for text in ("सटीक बाज़ार मूल्य", "कुल बाज़ार मूल्य", "बड़ा बाज़ार पूंजीकरण"):
        assert not warned(text), text
    for text in ("गिरता बाज़ार", "खुले बाज़ार में"):
        assert warned(text), text


def test_long_run_microfixes():
    def first(text):
        return {f["found"]: f["suggestion"] for f in staging.vet_text(text, real())}
    assert first("पाठ पर वापसी")["पर वापसी"] == "पर लौटना"
    assert "पर वापसी" not in first("पुराने स्तर पर वापसी की गति")
    assert first("पुराने स्तर पर वापसी की गति")["स्तर पर वापसी की"] == "स्तर पर पुनर्प्राप्ति की"
    assert first("भाव बदलने लगा")["बदलने लगा"] == "परिवर्तित होने लगा"
    assert first("वह अपना मिश्रण बदलता है")["बदलता"] == "परिवर्तित करता"


def test_leak_guard_catches_copied_text(tmp_path):
    sys.path.insert(0, str(ROOT / "scripts/lexicon"))
    from leak_guard import leaks
    (tmp_path / "a.hi.md").write_text("यह एक बनाई हुई परीक्षण पंक्ति है। दूसरा वाक्य।\n", encoding="utf-8")
    batch = {"b": [{"senses": [{"id": "x.1", "examples": ["एक बनाई हुई परीक्षण", "दूसरा वाक्य"],
                                "counterexamples": ["बिल्कुल नया वाक्य यहाँ लिखा", "वाक्य है"]}]}]}
    assert sorted(t for _, _, t in leaks(batch, tmp_path)) == ["एक बनाई हुई परीक्षण", "दूसरा वाक्य"]


def test_promotion_cleanup_removes_and_updates_live_rules():
    sys.path.insert(0, str(ROOT / "scripts/lexicon"))
    from promote_approved import apply_cleanup
    register = {"urdu_to_hindi": {"कमीज़": "शर्ट", "**Fixed Deposit**": "फिक्स्ड डिपॉजिट", "कैद": "बंद"}}
    assert apply_cleanup(register)["urdu_to_hindi"] == {"**Fixed Deposit**": "सावधि निक्षेप (Fixed Deposit)", "कैद": "बंद"}
    assert "कमीज़" in register["urdu_to_hindi"]


def test_rare_words_carry_english_once_and_no_urdu():
    rules = staging.load_rules(str(BATCHES))
    for line in (BATCHES.parent / "rare_word_glosses.tsv").read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            continue
        pure, english, source = line.split("\t")
        found = staging.vet_text(f"{source}।\n{source}।", rules)
        assert found[0]["suggestion"].startswith(pure) and f"({english})" in found[0]["suggestion"], source
        assert f"({english})" not in found[1]["suggestion"], source

def test_english_gloss_gets_no_second_bracket():
    found = staging.vet_text("फिक्स्ड डिपॉजिट", real())
    assert found[0]["suggestion"].count("(") == 1
