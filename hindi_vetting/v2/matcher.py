"""The one matcher, used by the library and the command line alike.

Order of precedence: protected name, then longest active match, then leftmost. An entry that is off is never
compiled, so it can neither match nor hide anything. The level of an entry plays no part in matching.
"""
from collections import namedtuple
from functools import lru_cache
from pathlib import Path

from . import agreement
from .data import level_of, load_data, load_profile, source_forms, target_form, is_homograph
from .document import FORMATS, position, read
from .normalize import loose, strict, words

GAP_TOKENS = frozenset(loose(w) for w in ("ही", "भी", "नहीं", "तो"))
NUMBER = "#NUM"
NUMBER_WORDS = frozenset(loose(w) for w in """एक दो तीन चार पाँच छह छः सात आठ नौ दस बीस तीस चालीस पचास साठ सत्तर अस्सी नब्बे
सौ सैकड़ों हज़ार हज़ारों लाख लाखों करोड़ करोड़ों डेढ़ ढाई""".split())
AGREEMENT = "check gender agreement around the replacement"
CHOOSE = "no context word decides the sense; choose by meaning"
HOMOGRAPH = "an Indic word is spelled the same; if that is meant, add <!-- hindi-ok: {} -->"

Form = namedtuple("Form", "parts key cells entry gaps")
Sense = namedtuple("Sense", "facts before after not_before not_after not_within earlier not_earlier")
Candidate = namedtuple("Candidate", "start end form senses chosen")


def _context(facts, name):
    return tuple(tuple(NUMBER if w == NUMBER else loose(w) for w in _split(phrase)) for phrase in facts.get(name, ()))


def _split(phrase):
    result = []
    for word in phrase.split():
        result += [NUMBER] if word == NUMBER else words(word)
    return result


def _compile_sense(facts):
    return Sense(facts, *(_context(facts, name) for name in Sense._fields[1:]))


def _end_of(keys, start, parts, gaps):
    """Index of the last token of `parts` from `start`, with gap words allowed inside; None if they are not there."""
    index, matched = start, 0
    while index < len(keys) and matched < len(parts):
        if keys[index] == parts[matched]:
            matched += 1
        elif not matched or keys[index] not in gaps:
            return None
        index += 1
    return index - 1 if matched == len(parts) else None


def _is(word, wanted):
    return word == wanted or (wanted == NUMBER and (word.isdigit() or word in NUMBER_WORDS))


def _beside(keys, at, step, phrases, gaps):
    """Does one of `phrases` stand directly before (step -1) or after (step 1) position `at`?"""
    for phrase in phrases:
        wanted, index, matched = phrase[::step], at + step, 0
        while 0 <= index < len(keys) and matched < len(wanted):
            if _is(keys[index], wanted[matched]):
                matched += 1
            elif keys[index] not in gaps:
                break
            index += step
        if matched == len(wanted):
            return True
    return False


def _within(keys, start, end, phrases, gaps):
    for phrase in phrases:
        for at in range(max(0, start - 2 * len(phrase)), start + 1):
            last = _end_of(keys, at, phrase, gaps)
            if last is not None and last >= end:
                return True
    return False


def _earlier(keys, start, phrases):
    """Does one of `phrases` stand anywhere before position `start`?"""
    return any(tuple(keys[i:i + len(p)]) == p for p in phrases for i in range(start - len(p) + 1))


def _state(sense, keys, start, end, gaps):
    """'fires', 'untriggered' (a required neighbour is missing) or 'blocked'."""
    if (_beside(keys, start, -1, sense.not_before, gaps) or _beside(keys, end, 1, sense.not_after, gaps)
            or _within(keys, start, end, sense.not_within, gaps) or _earlier(keys, start, sense.not_earlier)):
        return "blocked"
    if sense.earlier and not _earlier(keys, start, sense.earlier):
        return "untriggered"
    if sense.before and not _beside(keys, start, -1, sense.before, gaps):
        return "untriggered"
    if sense.after and not _beside(keys, end, 1, sense.after, gaps):
        return "untriggered"
    return "fires"


class Checker:
    """Entries, targets and names compiled under one profile. `local` holds a repository's own settings."""

    def __init__(self, data, profile, levels=None, keep=(), front_fields=()):
        self.data, self.profile = data, profile
        self.front_fields = tuple(front_fields)
        keep_loose, self.kept = {words(w): w for w in keep}, {}
        self.decisions = {}
        self._index, self._compiled, self._lemmas = {}, {}, {}
        for entry in data.entries.values():
            self.decisions[entry["id"]] = level_of(entry, profile, levels)
            spellings = {words(s) for s in (entry["lemma"], *entry.get("variants", ()))}
            for spelling in spellings & set(keep_loose):
                self.kept[keep_loose[spelling]] = entry["id"]
            if self.level(entry["id"]) != "off":
                self._compile(entry, spellings)
        # An allowed word that is no entry of its own (a name, a phrase) is protected as it is written.
        names = [n["name"] for n in data.names] + [w for w in keep if w not in self.kept]
        self._names = {}
        for name in names:
            parts = words(name)
            self._names.setdefault(parts[0], set()).add(parts)

    def level(self, entry_id):
        return "off" if entry_id in self.kept.values() else self.decisions[entry_id].level

    def _compile(self, entry, spellings):
        is_strict = entry.get("strict_nukta", False)
        gaps = GAP_TOKENS if entry.get("allow_gap_tokens", True) else frozenset()
        cells = {}
        for form, cell in source_forms(entry):
            found = cells.setdefault(words(form, strict if is_strict else loose), [])
            if cell not in found:
                found.append(cell)
        for parts, where in cells.items():
            first = loose(parts[0])
            self._index.setdefault(first, []).append(Form(parts, is_strict, tuple(where), entry["id"], gaps))
        self._compiled[entry["id"]] = (
            [_compile_sense(s) for s in entry["senses"]],
            [s for s in map(_compile_sense, ({"not_within": [], **p} for p in entry.get("protected_senses", ())))
             if s.before or s.after],
        )
        self._lemmas[entry["id"]] = spellings

    # ------------------------------------------------------------ matching

    def _senses(self, form, keys, start, end):
        """(senses that apply, True if the context chose them); no senses means no finding."""
        senses, protected = self._compiled[form.entry]
        if any(_state(p, keys, start, end, form.gaps) == "fires" for p in protected):
            return [], True
        states = [(_state(s, keys, start, end, form.gaps), s) for s in senses]
        fires = [s for state, s in states if state == "fires"]
        cued = [s for s in fires if s.before or s.after or s.earlier]
        if fires:
            return cued or fires, True
        if is_homograph(self.data.entries[form.entry]):
            return [], True
        return [s for state, s in states if state == "untriggered"], False

    def _candidates(self, keys, exact):
        for start, key in enumerate(keys):
            for form in self._index.get(key, ()):
                end = _end_of(exact if form.key else keys, start, form.parts, form.gaps)
                if end is not None:
                    senses, chosen = self._senses(form, keys, start, end)
                    if senses:
                        yield Candidate(start, end, form, senses, chosen)

    def _locked(self, keys, waived):
        locked = set()
        for start, key in enumerate(keys):
            for parts in (*self._names.get(key, ()), *waived[start]):
                if tuple(keys[start:start + len(parts)]) == parts:
                    locked.update(range(start, start + len(parts)))
        return locked

    def _run(self, tokens, waivers):
        """Accepted candidates in one unbroken run of words."""
        keys, exact = [loose(t.text) for t in tokens], [strict(t.text) for t in tokens]
        candidates = list(self._candidates(keys, exact))
        if not candidates:
            return keys, []
        waived = [waivers.get(t.line, ()) for t in tokens]
        locked, accepted = self._locked(keys, waived), []
        for c in sorted(candidates, key=lambda c: (-len(c.form.parts), c.start, not c.chosen, c.form.entry)):
            span = range(c.start, c.end + 1)
            if locked.isdisjoint(span):
                locked.update(span)
                # A waived lemma covers its inflected forms too.
                if not self._lemmas[c.form.entry] & set(waived[c.start]):
                    accepted.append(c)
        return keys, sorted(accepted)

    def check(self, text, format="markdown"):
        """Findings in document order."""
        document = read(text, format, self.front_fields)
        findings, introduced, run, in_body = [], set(), [], False
        for token in (*document.tokens, None):
            if run and (token is None or not token.joined):
                keys, accepted = self._run(run, document.waivers)
                for candidate in accepted:
                    # English inside brackets explains the Hindi before it.
                    if run[candidate.start].bracketed and run[candidate.start].text.isascii():
                        continue
                    # The body introduces its English terms afresh: a title or description is not the article.
                    if not in_body and run[candidate.start].start >= document.body:
                        introduced.clear()
                        in_body = True
                    findings.append(self._finding(document, run, keys, candidate, introduced))
                run = []
            if token:
                run.append(token)
        return sorted(findings, key=lambda f: (f["line"], f["column"]))  # attribute values are read last

    # ------------------------------------------------------------ reporting

    def _finding(self, document, run, keys, candidate, introduced):
        entry = self.data.entries[candidate.form.entry]
        start, end = run[candidate.start].start, run[candidate.end].end
        line, column = position(document, start)
        end_line, end_column = position(document, end)
        nearby = next((k for k in keys[candidate.end + 1:] if k not in GAP_TOKENS), None)
        oblique = nearby in agreement.POSTPOSITIONS
        options, alternatives, other_forms, gloss_rules, clash, advice = [], [], [], [], False, []
        for sense in candidate.senses:
            if sense.facts.get("advice"):
                advice.append(sense.facts["advice"])
            for rank, lemma in enumerate(sense.facts["to"]):
                form, others = target_form(lemma, self.data.targets, candidate.form.cells, oblique)
                form = _with_gaps(form, run, keys, candidate)
                if rank:
                    alternatives.append(form)
                    continue
                gender = self.data.targets[lemma].get("gender")
                clash = clash or bool(gender and entry.get("gender") and gender != entry["gender"])
                other_forms += others
                gloss = sense.facts.get("english_gloss") or entry.get("english_gloss")
                if gloss:
                    gloss_rules.append(gloss["rule"])
                    shown = f"({gloss['text']})"
                    since = document.body if start >= document.body else 0
                    if (lemma, shown) not in introduced and shown not in document.text[since:end + len(shown) + 2]:
                        form += " " + shown
                    introduced.add((lemma, shown))
                options.append(form)
        advisories = list(dict.fromkeys(advice))
        if not candidate.chosen:
            advisories.append(CHOOSE)
        if clash and agreement.at_risk(keys, candidate.start, candidate.end):
            advisories.append(AGREEMENT)
        if entry.get("protected_senses"):
            advisories.append(HOMOGRAPH.format(entry["lemma"]))
        options = list(dict.fromkeys(options))
        decision = self.decisions[entry["id"]]
        return {
            "line": line, "column": column, "end_line": end_line, "end_column": end_column,
            "start": start, "end": end,
            "found": document.text[start:end], "term": entry["lemma"], "entry": entry["id"],
            "rule": "english_term" if entry["origin"] == "english" else "loanword",
            "level": decision.level, "because": decision.because,
            "senses": [s.facts["id"] for s in candidate.senses],
            "suggestion": " / ".join(options),
            "alternatives": [a for a in dict.fromkeys(alternatives) if a not in options],
            "other_forms": list(dict.fromkeys(other_forms)),
            "gloss_rule": gloss_rules[0] if gloss_rules else None,
            "advisories": advisories,
        }


def _with_gaps(target, run, keys, candidate):
    """Put ही, भी, नहीं or तो from inside the match back into the replacement; dropping नहीं would reverse it."""
    parts, matched, result = candidate.form.parts, 0, target.split(" ")
    same_length, inserted = len(result) == len(parts), 0
    compare = strict if candidate.form.key else loose
    for token in run[candidate.start:candidate.end + 1]:
        if matched < len(parts) and compare(token.text) == parts[matched]:
            matched += 1
            continue
        if same_length:
            at = matched + inserted
        else:
            at = 0 if loose(token.text) == loose("नहीं") else 1 + inserted
        result.insert(at, token.text)
        inserted += 1
    return " ".join(result)


@lru_cache(maxsize=8)
def load_checker(profile="pure"):
    return Checker(load_data(), load_profile(profile))


def vet_text(text, checker=None, format="markdown"):
    return (checker or load_checker()).check(text, format)


def vet_file(path, checker=None):
    path = Path(path)
    # newline="" keeps \r\n, so that offsets stay those of the file.
    with open(path, encoding="utf-8", newline="") as handle:
        return vet_text(handle.read(), checker, FORMATS.get(path.suffix.lower(), "markdown"))
