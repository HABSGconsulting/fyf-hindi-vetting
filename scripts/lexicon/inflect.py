"""Paired inflections for draft senses. Gender comes from Kaikki, with a small hand list as fallback."""
from common import CACHE, DATA, folded
from kaikki_index import build

POSTPOSITIONS = {"का", "के", "की", "को", "से", "में", "पर", "तक", "हेतु", "लिए"}
INVARIANT_AA = {"क्रेता", "विक्रेता", "राजा", "पिता", "नेता", "कर्ता", "श्रोता", "अभिकर्ता", "दाता"}

# infinitive, habitual m/f/pl, perfective m/f/pl, subjunctive, imperative
VERBS = {
    "करना": "करना करता करती करते किया की किए करें करो",
    "होना": "होना होता होती होते हुआ हुई हुए हों हो",
    "देना": "देना देता देती देते दिया दी दिए दें दो",
    "लेना": "लेना लेता लेती लेते लिया ली लिए लें लो",
    "जाना": "जाना जाता जाती जाते गया गई गए जाएँ जाओ",
    "आना": "आना आता आती आते आया आई आए आएँ आओ",
}


def _genders():
    result = {w: i["genders"][0] for w, i in KAIKKI.items() if len(i["genders"]) == 1}
    for line in (DATA / "gender.txt").read_text(encoding="utf-8").splitlines():
        if ":" in line:
            gender, words = line.split(":", 1)
            result.update({folded(w): gender.strip() for w in words.split()})
    return result


KAIKKI = build()
GENDERS = _genders()


def _split(phrase):
    """('प्रथम सार्वजनिक', 'निर्गम', ' (IPO)') so only the head word is inflected."""
    bracket = ""
    if " (" in phrase:
        phrase, rest = phrase.split(" (", 1)
        bracket = " (" + rest
    head, _, last = phrase.rpartition(" ")
    return head, last, bracket


def _join(head, last, bracket):
    return (head + " " if head else "") + last + bracket


def gender_of(phrase):
    _, last, _ = _split(phrase)
    key = folded(last)
    return GENDERS.get(key) or GENDERS.get(folded(last.rpartition("-")[2]))


def decline(word, gender):
    """[direct singular, direct plural, oblique singular, oblique plural]."""
    if word.endswith("ा") and gender == "m" and folded(word.rpartition("-")[2]) not in {folded(w) for w in INVARIANT_AA} \
            and not word.endswith("दाता"):
        stem = word[:-1]
        return [word, stem + "े", stem + "े", stem + "ों"]
    if word.endswith("ई"):  # सच्चाई, भरपाई: independent vowel
        stem = word[:-1]
        if gender == "f":
            return [word, stem + "इयाँ", word, stem + "इयों"]
        return [word, word, word, stem + "इयों"]
    if word.endswith(("ी", "ि")):
        stem = word[:-1]
        if gender == "f":
            return [word, stem + "ियाँ", word, stem + "ियों"]
        return [word, word, word, stem + "ियों"]
    if gender == "f":
        if word.endswith("ा"):
            return [word, word + "एँ", word, word + "ओं"]
        return [word, word + "ें", word, word + "ों"]
    if word.endswith("ा"):
        return [word, word, word, word + "ओं"]
    if word.endswith(("ू", "ु")):
        return [word, word, word, word[:-1] + "ुओं"]
    return [word, word, word, word + "ों"]


def adjective(word):
    """[masculine, masculine oblique/plural, feminine]; None for invariable adjectives."""
    if word.endswith("ा"):
        return [word, word[:-1] + "े", word[:-1] + "ी"]
    return None


def verb(phrase):
    """Core forms of the last word of a verb or verb phrase, in the order used by VERBS."""
    head, last, bracket = _split(phrase)
    if last in VERBS:
        forms = VERBS[last].split()[:9]
    elif last.endswith("ना") and len(last) > 3:
        stem = last[:-2]
        if stem.endswith(("े", "ो", "ी", "ू")):
            return None
        endings = ("ना", "ता", "ती", "ते", "या", "ई", "ए", "एँ", "ओ") if stem.endswith("ा") \
            else ("ना", "ता", "ती", "ते", "ा", "ी", "े", "ें", "ो")
        forms = [stem + s for s in endings]
    else:
        return None
    return [_join(head, form, bracket) for form in forms]


def unattested(pos, pairs):
    """Generated forms that Kaikki's own inflection tables for the headword do not list."""
    source, target = pairs[0]
    missing = []
    for index, lemma in enumerate((source, target)):
        head = folded(_split(lemma)[1])
        info = KAIKKI.get(head)
        if not info or len(info["forms"]) < 3 or (pos == "noun" and "noun" not in info["pos"]) \
                or (pos == "verb" and "verb" not in info["pos"]) or (pos == "adjective" and "adj" not in info["pos"]):
            continue
        def spelling(form):
            return form.replace("ये", "ए").replace("यी", "ई").replace("यें", "एँ").replace("एं", "एँ")

        attested = {spelling(f) for f in [*info["forms"], head]}
        for pair in pairs[1:]:
            form = folded(_split(pair[index])[1])
            if spelling(form) not in attested and form not in missing:
                missing.append(form)
    return missing


def expand(pos, pairs):
    """(pairs with generated inflections, gender_changes, reason_not_expanded or None)."""
    source, target = pairs[0]
    given = {folded(s) for s, _ in pairs}
    extra, changes, reason = [], False, None
    core = source.split(" (")[0]
    if pos == "verb":
        forms, targets = verb(source), verb(target)
        if forms and targets:
            extra = list(zip(forms, targets))
        else:
            reason = "verb not regular"
    elif set(core.split()) & POSTPOSITIONS or set(target.split(" (")[0].split()) & POSTPOSITIONS:
        reason = "postposition phrase: inflect by hand" if pos == "noun" else None
    elif pos == "noun":
        g1, g2 = gender_of(source), gender_of(target)
        changes = bool(g1 and g2 and g1 != g2)
        if not g1 or not g2:
            reason = "gender unknown: " + ", ".join(w for w, g in ((source, g1), (target, g2)) if not g)
        else:
            h1, w1, b1 = _split(source)
            h2, w2, b2 = _split(target)
            extra = [(_join(h1, a, b1), _join(h2, b, b2)) for a, b in zip(decline(w1, g1), decline(w2, g2))]
    elif pos == "adjective":
        h1, w1, b1 = _split(source)
        h2, w2, b2 = _split(target)
        forms = adjective(w1)
        if forms:
            targets = adjective(w2) or [w2] * 3
            extra = [(_join(h1, a, b1), _join(h2, b, b2)) for a, b in zip(forms, targets)]
    result = [list(p) for p in pairs]
    for form, replacement in extra:
        if folded(form) not in given and folded(form) != folded(replacement):
            given.add(folded(form))
            result.append([form, replacement])
    return result, changes, reason
