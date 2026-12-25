"""Regression tests for 1.10.2."""
import re

import hindi_vetting as h
from hindi_vetting.core import norm


def applied(text):
    result = norm(text)
    for finding in h.vet_text(text, h.load_register()):
        result = result.replace(finding["found"], finding["suggestion"].split(" / ")[0])
    return result


def test_a_replacement_does_not_double_the_postposition():
    for text in ("परिश्रम की बदौलत सफलता मिली।", "इसकी बदौलत काम हुआ।", "जालपृष्ठ के ज़रिए भुगतान करें।",
                 "इसके जरिए भुगतान करें।", "महँगाई के बावजूद बचत बढ़ी।"):
        result = applied(text)
        assert result != norm(text), text
        assert not re.search(r"(के|की) (के|की) ", result), result


def test_no_single_word_suggestion_starts_with_ke_or_ki():
    for word, suggestion in h.load_register()["urdu_to_hindi"].items():
        assert not suggestion.startswith(("के ", "की ")), (word, suggestion)
