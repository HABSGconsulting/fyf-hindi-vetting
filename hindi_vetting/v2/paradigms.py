"""Word forms from a named paradigm. Nothing is guessed from a word's ending at match time.

A noun has four cells: sg_dir, pl_dir, sg_obl, pl_obl. A marked adjective has m_sg, m_pl and f.
The paradigm applies to the end of the string, so a phrase inflects on its last word.
"""
NOUN = ("sg_dir", "pl_dir", "sg_obl", "pl_obl")
SINGULAR = ("sg_dir", "sg_obl")
PARADIGMS = ("m_marked", "m_unmarked", "m_unmarked_a", "f_i", "f_ya", "f_unmarked", "u_shortening",
             "adj_marked", "invariable")
GENDER = {"m_marked": "m", "m_unmarked": "m", "m_unmarked_a": "m", "f_i": "f", "f_ya": "f", "f_unmarked": "f"}
_CONSONANT_END = "\u093c"


def _is_consonant(char):
    return "\u0915" <= char <= "\u0939" or char == _CONSONANT_END or "\u0958" <= char <= "\u095f"


def _oblique_plural(word):
    """ों after a consonant, ओं after a vowel; ी and ई shorten."""
    if _is_consonant(word[-1]):
        return word + "ों"
    if word[-1] in "ीि":
        return word[:-1] + "ियों"
    if word[-1] in "ईइ":
        return word[:-1] + "इयों"
    return word + "ओं"


def _noun(word, paradigm, gender):
    if paradigm == "m_marked":  # वादा, रुपया
        stem = word[:-1]
        return word, stem + "े", stem + "े", stem + "ों"
    if paradigm in ("m_unmarked", "m_unmarked_a"):  # साल, आदमी; क्रेता
        return word, word, word, _oblique_plural(word)
    if paradigm == "f_i":  # गलती, विपणि, दवाई
        return word, _oblique_plural(word)[:-2] + "ाँ", word, _oblique_plural(word)
    if paradigm == "f_ya":  # चिड़िया
        return word, word + "ँ", word, word[:-1] + "ों"
    if paradigm == "f_unmarked":  # किताब; सज़ा, वस्तु
        return word, word + ("ें" if _is_consonant(word[-1]) else "एँ"), word, _oblique_plural(word)
    if paradigm == "u_shortening":  # आरज़ू (f), आलू (m)
        short = word[:-1] + "ु"
        return word, (short + "एँ" if gender == "f" else word), word, short + "ओं"
    raise ValueError(f"unknown paradigm {paradigm!r}")


ENDINGS = {
    "m_marked": lambda w: w[-1] == "ा",
    "m_unmarked": lambda w: w[-1] != "ा" and w[-1] != "ू",
    "m_unmarked_a": lambda w: w[-1] == "ा",
    "f_i": lambda w: w[-1] in "ीिई",
    "f_ya": lambda w: w.endswith("िया"),
    "f_unmarked": lambda w: w[-1] not in "ीिईू" and not w.endswith("िया"),
    "u_shortening": lambda w: w[-1] == "ू",
    "adj_marked": lambda w: w[-1] == "ा",
    "invariable": lambda w: True,
}


def forms(lemma, paradigm, gender=None, singular_only=False, override=None):
    """{cell: form}, in cell order. An override of None leaves a form out, because it is also another word."""
    if paradigm == "invariable":
        cells = {"base": lemma}
    elif paradigm == "adj_marked":
        cells = {"m_sg": lemma, "m_pl": lemma[:-1] + "े", "f": lemma[:-1] + "ी"}
    else:
        cells = dict(zip(NOUN, _noun(lemma, paradigm, gender)))
        if singular_only:
            cells = {cell: cells[cell] for cell in SINGULAR}
    if override:
        # Named cells (verb forms of a phrase) replace the bare lemma of an invariable.
        if paradigm == "invariable":
            cells = {}
        cells.update(override)
        cells = {cell: form for cell, form in cells.items() if form is not None}
    return cells
