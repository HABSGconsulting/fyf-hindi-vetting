"""Regression tests for 1.10.1."""
import json
from pathlib import Path

import hindi_vetting as h
from hindi_vetting import engine

PACKAGE = Path(h.__file__).resolve().parent


def found(text):
    return [(f["found"], f["suggestion"]) for f in h.vet_text(text, h.load_register())]


def test_bavajood_does_not_double_ke():
    for text in ("महँगाई के बावजूद बचत बढ़ी।", "इसके बावजूद काम हुआ।"):
        (word, suggestion), = found(text)
        assert "के के" not in text.replace(word, suggestion)


def test_mahaul_is_flagged_and_dead_keys_are_gone():
    assert found("माहौल") == [("माहौल", "वातावरण")]
    flat = h.load_register()["urdu_to_hindi"]
    keep = set(h.load_register()["keep_as_is"])
    assert not keep & set(flat)
    for key in flat:
        assert not any("\u0600" <= c <= "\u06ff" for c in key), key
        assert any("\u0900" <= c <= "\u097f" for c in key), key


def test_no_lexicon_replacement_is_itself_flagged():
    """Replacements only; optional alternatives are an editorial matter."""
    register = h.load_register()
    bad = []
    for path in sorted((PACKAGE / "lexicon").glob("wave_*.json")):
        for entry in json.loads(path.read_text(encoding="utf-8")):
            for sense in entry["senses"]:
                for text in [target for _, target in sense["replace"]]:
                    bad += [(entry["lemma"], text, f["found"]) for f in h.vet_text(text, register)]
    assert bad == []
