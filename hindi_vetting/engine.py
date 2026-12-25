"""Context engine for multi-sense lexicon entries.

`hindi-vet` runs the approved entries in hindi_vetting/lexicon/ beside the flat register, as warnings
only. `hindi-vet --staging-rules DIR` runs draft batches on their own, as advice.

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

LEXICON = Path(__file__).resolve().parent / "lexicon"
NAMES = "statutory_names.txt"
WAVES = ("A", "B", "C")

TOKEN = re.compile(r"[\u0900-\u0963\u0966-\u097f\u200c\u200d]+|[A-Za-z]+|[0-9]+")
BREAK = re.compile(r"[।॥!?;:,|\[\]{}\"“”‘’—–]|\.(?![0-9])")
WORD_OR_BRACKET = re.compile(TOKEN.pattern + r"|[()]")
BRACKETS = frozenset("()")
COMMENT = re.compile(r"<!--.*?-->")
WAIVER = re.compile(r"<!--\s*hindi-ok:\s*(.*?)\s*-->")
LINK_TARGET = re.compile(r"\((?:https?://|/)[^)]*\)")

# Words that change with the gender or number of the noun they belong to.
def _words(text):
    return frozenset(folded(w) for w in text.split())


GENITIVE = _words("का की के")
# Before the noun: possessives and inflecting adjectives. A genitive counts only here; after the noun
# it agrees with what follows it (विपणि के उतार-चढ़ाव), so replacing the noun cannot break it.
MODIFIERS = _words("""मेरा मेरी मेरे तेरा तेरी तेरे हमारा हमारी हमारे तुम्हारा तुम्हारी तुम्हारे आपका आपकी आपके
उसका उसकी उसके इसका इसकी इसके उनका उनकी उनके इनका इनकी इनके जिसका जिसकी जिसके अपना अपनी अपने
अच्छा अच्छी अच्छे बड़ा बड़ी बड़े छोटा छोटी छोटे लंबा लंबी लंबे ऊँचा ऊँची ऊँचे नया नयी नई नये नए पुराना पुरानी पुराने
पूरा पूरी पूरे सारा सारी सारे गहरा गहरी गहरे खुला खुली खुले कैसा कैसी कैसे ऐसा ऐसी ऐसे वैसा वैसी वैसे जैसा जैसी जैसे
गिरता गिरती गिरते चढ़ता चढ़ती चढ़ते बढ़ता बढ़ती बढ़ते घटता घटती घटते उभरता उभरती उभरते""")
# After the noun: only verbs and predicates can agree with it, and not once a postposition intervenes.
PREDICATES = MODIFIERS | _words("""हुआ हुई हुए होता होती होते रहता रहती रहते रहा रही रहे गया गई गए था थी थे सकता सकती सकते
गिरा गिरी गिरे चढ़ा चढ़ी चढ़े टूटा टूटी टूटे बढ़ा बढ़ी बढ़े घटा घटी घटे वाला वाली वाले करता करती करते पड़ता पड़ती पड़ते""")
POSTPOSITIONS = _words("का की के को से में पर तक ने")
# "के बाद विपणि": this के belongs to बाद, not to the noun that follows.
COMPOUND_TAILS = _words("बाद लिए साथ अनुसार पहले दौरान बीच पास ऊपर नीचे कारण बिना अलावा समय")
# "बाज़ार मूल्य": the noun only qualifies the next one, so agreement belongs to that head noun.
COMPOUND_HEADS = _words("""मूल्य मूल्यों दर दरें दरों भाव पूंजीकरण पूँजीकरण प्रबंधक खाता खाते खातों अधिनियम प्रतिफल आँकड़े आँकड़ों
विनिमय चक्र प्रवाह संतुलन जोखिम उतार विश्लेषण अनुसंधान सूचकांक पूँजी व्यवस्था प्रणाली समिति विभाग निरीक्षक""")
HABITUAL = re.compile(r"(ता|ती|ते)$")
COPULA = _words("है हैं था थी थे")


def _agreement_at_risk(words, start, end):
    if end + 1 < len(words) and words[end + 1] in COMPOUND_HEADS:
        return False
    before = words[max(0, start - 3):start]
    for i, word in enumerate(before):
        if (word in MODIFIERS or word in GENITIVE) and not (i + 1 < len(before) and before[i + 1] in COMPOUND_TAILS):
            return True
    after = words[end + 1:end + 4]
    if not after or after[0] in POSTPOSITIONS:
        return False
    return any(w in PREDICATES or (HABITUAL.search(w) and i + 1 < len(after) and after[i + 1] in COPULA)
               for i, w in enumerate(after))


AGREEMENT = "check gender/number agreement around the replacement"
BRACKET = re.compile(r" \([A-Za-z][^()]*\)")

Rule = namedtuple("Rule", "id lemma homograph sense forms prev next not_prev not_next earlier not_earlier within gaps")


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
        earlier=conditions("earlier_any"), not_earlier=conditions("not_earlier_any"),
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
            elif word not in gaps and word not in BRACKETS:
                break
            index += step
        if parts and matched == len(parts):
            return True
    return False


def _before(words, start, wanted):
    """True when one of `wanted` occurs anywhere earlier in the same punctuation-free run."""
    return any(tuple(words[i:i + len(parts)]) == parts for parts in wanted for i in range(start - len(parts) + 1))


def _state(rule, words, start, end):
    """'fires', 'untriggered' (only a required neighbour is missing) or 'blocked'."""
    for parts in rule.within:
        for a in range(max(0, start - 2 * len(parts)), start + 1):
            z = _end_of(words, a, parts, rule.gaps)
            if z is not None and z >= end:
                return "blocked"
    if _beside(words, start, -1, rule.not_prev, rule.gaps) or _beside(words, end, 1, rule.not_next, rule.gaps):
        return "blocked"
    if _before(words, start, rule.not_earlier):
        return "blocked"
    if rule.earlier and not _before(words, start, rule.earlier):
        return "untriggered"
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

    def __init__(self, entries, names=()):
        # Official names are quoted as they are: their tokens are locked before any rule runs.
        self.names = tuple(_parts(name) for name in names)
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

    def segment(self, words, taken=()):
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
        for parts in (*self.names, *taken):
            for start in range(len(words) - len(parts) + 1):
                if tuple(words[start:start + len(parts)]) == parts:
                    locked.update(range(start, start + len(parts)))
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
    """Compile a batch file, or every *.json batch in a directory. Cached per path.

    `statutory_names.txt` beside the batch directory lists official names that are never flagged.
    """
    path = Path(path)
    files = sorted(path.glob("*.json")) if path.is_dir() else [path]
    entries = [e for f in files for e in json.loads(f.read_text(encoding="utf-8"))]
    if not entries:
        raise ValueError(f"no staged entries in {path}")
    directory = path if path.is_dir() else path.parent
    return Rules(entries, _names(directory if (directory / NAMES).is_file() else directory.parent))


def _names(directory):
    path = directory / NAMES
    lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    return [line.strip() for line in lines if line.strip() and not line.startswith("#")]


@lru_cache(maxsize=4)
def load_lexicon(directory=LEXICON):
    """(rules, {sense id: wave}) for the promoted entries, or None when no entry is promoted."""
    directory = Path(directory)
    entries, waves = [], {}
    for wave in WAVES:
        path = directory / f"wave_{wave.lower()}.json"
        for entry in json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []:
            entries.append(entry)
            waves.update({sense["id"]: wave for sense in entry["senses"]})
    return (Rules(entries, _names(directory)), waves) if entries else None


def lexicon_findings(text, lexicon, taken=None):
    """Findings in the shape the CLI prints. They warn and never fail a run.

    `taken` is {line number: [words the flat register already flagged]}; those words are left alone.
    """
    rules, waves = lexicon
    return [{"line": f["line"], "term": f["term"], "found": f["found"], "suggestion": f["suggestion"],
             "alternatives": f["alternatives"], "advisories": f["advisories"], "category": "lexicon",
             "wave": waves[f["rule_id"].split(",")[0]], "rule_id": f["rule_id"], "severity": "warning",
             "status": "approved"} for f in vet_text(text, rules, taken)]


def validate_lexicon(directory=LEXICON):
    """Errors in the promoted entries: each example must be reported and each counterexample must not."""
    lexicon = load_lexicon(directory)
    if not lexicon:
        return []
    rules, waves = lexicon
    errors = []
    for wave in WAVES:
        path = Path(directory) / f"wave_{wave.lower()}.json"
        for entry in json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []:
            for sense in entry["senses"]:
                for key, wanted in (("examples", True), ("counterexamples", False)):
                    for text in sense.get(key, []):
                        hit = any(sense["id"] in f["rule_id"].split(",") for f in vet_text(text, rules))
                        if hit != wanted:
                            errors.append(f"{sense['id']}: {key[:-1]} {'not ' if wanted else ''}matched: {text!r}")
    return errors


def _finding(line_no, found, hits, chosen, agrees):
    rule = hits[0][0]
    advisories = []
    if not chosen:
        advisories.append("no sense trigger matched; choose by meaning")
    if agrees and any(r.sense.get("agreement_check") for r, _ in hits):
        advisories.append(AGREEMENT)
    if rule.homograph:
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


def vet_text(text, rules, taken=None):
    """Advisory findings. `<!-- hindi-ok: word, word -->` waives words on its line, or on the next
    line when the comment stands alone."""
    findings, pending, front, comment = [], set(), False, False
    introduced = set()  # English terms already shown in brackets once in this text
    warned = set()  # one agreement warning per word per text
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
            matches = list(WORD_OR_BRACKET.finditer(segment))
            words = [folded(m.group(0)) for m in matches]
            flagged = [_parts(word) for word in (taken or {}).get(line_no, ())]
            for start, end, hits, chosen in rules.segment(words, flagged):
                found = segment[matches[start].start():matches[end].end()]
                if folded(found) in waived or folded(hits[0][0].lemma) in waived:
                    continue
                finding = _finding(line_no, found, hits, chosen, _agreement_at_risk(words, start, end))
                for term in BRACKET.findall(finding["suggestion"]):
                    if term in introduced:
                        finding["suggestion"] = finding["suggestion"].replace(term, "")
                    introduced.add(term)
                if AGREEMENT in finding["advisories"]:
                    if finding["term"] in warned:
                        finding["advisories"].remove(AGREEMENT)
                    warned.add(finding["term"])
                findings.append(finding)
    return findings
