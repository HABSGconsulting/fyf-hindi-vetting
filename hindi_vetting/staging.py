"""Opt-in engine for the draft multi-sense batches in staging/batches/ (v1.10 prototype).

Nothing here runs unless it is asked for (`hindi-vet --staging-rules DIR`). Every finding is
advisory: the rules are drafts that no person has approved.

Matching is token based and nukta folded. Across all entries the longest source phrase wins and
locks its tokens; phrases never cross punctuation.
"""
import json
import re
import unicodedata
from collections import namedtuple
from functools import lru_cache
from pathlib import Path

from .schema import folded

TOKEN = re.compile(r"[\u0900-\u0963\u0966-\u097f\u200c\u200d]+|[A-Za-z]+|[0-9]+")
BREAK = re.compile(r"[।॥!?;:,|()\[\]{}\"“”‘’—–]|\.(?![0-9])")
COMMENT = re.compile(r"<!--.*?-->")
WAIVER = re.compile(r"<!--\s*hindi-ok:\s*(.*?)\s*-->")
LINK_TARGET = re.compile(r"\((?:https?://|/)[^)]*\)")

Rule = namedtuple("Rule", "id lemma homograph sense forms prev next not_prev not_next within gaps")


def _parts(text):
    return tuple(TOKEN.findall(folded(text)))


def compile_sense(sense, lemma="", homograph=False):
    when = sense.get("when", {})

    def conditions(key):
        return tuple(("#NUM",) if w == "#NUM" else tuple(folded(w).split()) for w in when.get(key, []))

    return Rule(
        id=sense.get("id"), lemma=lemma, homograph=homograph, sense=sense,
        forms=tuple((_parts(source), source, target) for source, target in sense.get("replace", [])),
        prev=conditions("prev_any"), next=conditions("next_any"),
        not_prev=conditions("not_prev_any"), not_next=conditions("not_next_any"),
        within=tuple(_parts(phrase) for phrase in when.get("not_within", [])),
        gaps=frozenset(folded(g) for g in when.get("allow_gap_tokens", [])),
    )


def _end_of(words, start, parts, gaps):
    """Index of the last token of `parts` starting at `start`, allowing gap words inside; else None."""
    index, matched = start, 0
    while index < len(words) and matched < len(parts):
        if words[index] == parts[matched]:
            matched += 1
        elif not (matched and words[index] in gaps):
            break
        index += 1
    return index - 1 if parts and matched == len(parts) else None


def _beside(words, position, step, wanted, gaps):
    """True when one of `wanted` (token tuples) sits next to `position`, skipping gap words."""
    for parts in wanted:
        parts = parts[::step]
        index, matched = position + step, 0
        while 0 <= index < len(words) and matched < len(parts):
            word = words[index]
            if word == parts[matched] or (parts[matched] == "#NUM" and word.isdigit()):
                matched += 1
            elif word not in gaps:
                break
            index += step
        if parts and matched == len(parts):
            return True
    return False


def _state(rule, words, start, end):
    """'fires', 'untriggered' (only a required neighbour is missing) or 'blocked'."""
    for parts in rule.within:
        for a in range(max(0, start - 2 * len(parts)), start + 1):
            z = _end_of(words, a, parts, rule.gaps)
            if z is not None and z >= end:
                return "blocked"
    if _beside(words, start, -1, rule.not_prev, rule.gaps) or _beside(words, end, 1, rule.not_next, rule.gaps):
        return "blocked"
    if rule.prev and not _beside(words, start, -1, rule.prev, rule.gaps):
        return "untriggered"
    if rule.next and not _beside(words, end, 1, rule.next, rule.gaps):
        return "untriggered"
    return "fires"


def matched_spans(sense, words):
    """(start, end) of every place in the folded tokens `words` where one sense fires."""
    rule = compile_sense(sense)
    for parts, _source, _target in rule.forms:
        for start, word in enumerate(words):
            if word != parts[0]:
                continue
            end = _end_of(words, start, parts, rule.gaps)
            if end is not None and _state(rule, words, start, end) == "fires":
                yield start, end


class Rules:
    """Every staged sense, indexed once by the first token of each source form."""

    def __init__(self, entries):
        self.index = {}
        self.entries = len(entries)
        self.senses = 0
        for entry in entries:
            for sense in entry.get("senses", []):
                rule = compile_sense(sense, entry.get("lemma", ""), bool(entry.get("indic_homograph")))
                self.senses += 1
                for parts, source, target in rule.forms:
                    if parts:
                        self.index.setdefault(parts[0], []).append((parts, source, target, rule))

    def segment(self, words):
        """[(start, end, [(rule, target)], chosen)] for one punctuation-free run of tokens.

        `chosen` is False for the fallback: the word is there but no sense's trigger is, so all
        senses are offered. Indic homographs get no fallback, to avoid flagging the other word.
        """
        fired, idle = {}, {}
        for start, word in enumerate(words):
            for parts, _source, target, rule in self.index.get(word, ()):
                end = _end_of(words, start, parts, rule.gaps)
                if end is None:
                    continue
                state = _state(rule, words, start, end)
                if state != "blocked":
                    bucket = fired if state == "fires" else idle
                    bucket.setdefault((len(parts), start, end), []).append((rule, target))
        locked, found = set(), []
        for bucket, chosen in ((fired, True), (idle, False)):
            for key in sorted(bucket, key=lambda k: (-k[0], k[1])):
                _size, start, end = key
                hits = bucket[key]
                if not chosen:
                    hits = [h for h in hits if not h[0].homograph]
                if hits and locked.isdisjoint(range(start, end + 1)):
                    locked.update(range(start, end + 1))
                    found.append((start, end, hits, chosen))
        return sorted(found, key=lambda item: item[0])


@lru_cache(maxsize=4)
def load_rules(path):
    """Compile a batch file, or every *.json batch in a directory. Cached per path."""
    path = Path(path)
    files = sorted(path.glob("*.json")) if path.is_dir() else [path]
    entries = [e for f in files for e in json.loads(f.read_text(encoding="utf-8"))]
    if not entries:
        raise ValueError(f"no staged entries in {path}")
    return Rules(entries)


def _finding(line_no, found, hits, chosen, homograph_note=True):
    rule = hits[0][0]
    advisories = []
    if not chosen:
        advisories.append("no sense trigger matched; choose by meaning")
    if any(r.sense.get("agreement_check") for r, _ in hits):
        advisories.append("check gender/number agreement around the replacement")
    if rule.homograph and homograph_note:
        advisories.append(f"homograph of an Indic word; if that is meant add <!-- hindi-ok: {found} -->")
    if any(r.sense.get("needs_review") for r, _ in hits):
        advisories.append("suggestion not yet reviewed")
    targets = list(dict.fromkeys(target for _, target in hits))
    return {
        "line": line_no,
        "term": rule.lemma,
        "found": found,
        "suggestion": " / ".join(targets),
        "alternatives": list(dict.fromkeys(a for r, _ in hits for a in r.sense.get("alternatives", []))),
        "category": "staged",
        "rule_id": ",".join(dict.fromkeys(r.id for r, _ in hits)),
        "advisories": advisories,
        "severity": "info",
        "status": "draft",
    }


def vet_text(text, rules):
    """Advisory findings. `<!-- hindi-ok: word, word -->` waives words on its line, or on the next
    line when the comment stands alone."""
    findings, pending, front, comment = [], set(), False, False
    for line_no, line in enumerate(unicodedata.normalize("NFC", text).splitlines(), 1):
        if line_no == 1 and line.strip() == "---":
            front = True
            continue
        if front:
            front = line.strip() != "---"
            continue
        waived = {folded(w.strip()) for found in WAIVER.findall(line) for w in found.split(",") if w.strip()}
        line = COMMENT.sub(" ", line)
        if comment:
            if "-->" not in line:
                continue
            line, comment = line.split("-->", 1)[1], False
        if "<!--" in line:
            line, comment = line.split("<!--", 1)[0], True
        if not line.strip():
            pending |= waived
            continue
        waived, pending = waived | pending, set()
        for segment in BREAK.split(LINK_TARGET.sub(" ", line)):
            matches = list(TOKEN.finditer(segment))
            words = [folded(m.group(0)) for m in matches]
            for start, end, hits, chosen in rules.segment(words):
                found = segment[matches[start].start():matches[end].end()]
                if folded(found) in waived or folded(hits[0][0].lemma) in waived:
                    continue
                findings.append(_finding(line_no, found, hits, chosen))
    return findings
