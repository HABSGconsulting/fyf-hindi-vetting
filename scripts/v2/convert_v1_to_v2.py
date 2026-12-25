#!/usr/bin/env python3
"""Turn every 1.x source into canonical entries under data/entries/, all unreviewed.

    python3 scripts/v2/convert_v1_to_v2.py            write data/ and .cache/v2_conversion_conflicts.md
    python3 scripts/v2/convert_v1_to_v2.py --check    write nothing; exit 1 if data/ would change

Order of authority: the hand-built entries (those without the `converted` flag), then the staged drafts
(wave A is a copy of some of them), then the register, then the finance glossary. The same sources always give
the same bytes.
"""
import argparse
import copy
import hashlib
import json
import re
import shutil
import sys
from collections import OrderedDict, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(HERE)]

import tables  # noqa: E402
from hindi_vetting.v2 import paradigms  # noqa: E402
from hindi_vetting.v2.agreement import POSTPOSITIONS  # noqa: E402
from hindi_vetting.v2.data import Data, canonical, lemma_forms, load_profile, source_forms  # noqa: E402
from hindi_vetting.v2.matcher import Checker  # noqa: E402
from hindi_vetting.v2.normalize import loose, strict, words  # noqa: E402

REGISTER = ROOT / "hindi_vetting" / "hindi_register.json"
BATCHES = ROOT / "staging" / "batches"
WAVE_A = ROOT / "hindi_vetting" / "lexicon" / "wave_a.json"
GENDERS = ROOT / "scripts" / "lexicon" / "data" / "gender.txt"
REPORT = ROOT / ".cache" / "v2_conversion_conflicts.md"

ORIGINS = {"ar": "arabic", "fa": "persian", "fa-cls": "persian", "en": "english", "pt": "portuguese",
           "trk": "turkic", "sa": "indic"}
BRACKET = re.compile(r"\s*\(([^()]*)\)")
GLOSS = re.compile(r"[A-Za-z][A-Za-z0-9 /&.-]{0,39}\Z")
VERB_CELLS = ("inf", "hab_m", "hab_f", "hab_pl", "past_m", "past_f", "past_pl", "sub", "imp_fam")
VERB_TABLE = {  # the light verbs, in the order of VERB_CELLS
    "करना": "करना करता करती करते किया की किए करें करो", "होना": "होना होता होती होते हुआ हुई हुए हों हो",
    "देना": "देना देता देती देते दिया दी दिए दें दो", "लेना": "लेना लेता लेती लेते लिया ली लिए लें लो",
    "जाना": "जाना जाता जाती जाते गया गई गए जाएँ जाओ", "आना": "आना आता आती आते आया आई आए आएँ आओ",
}
PREFIXES = ("गैर", "ग़ैर", "बे", "ना", "कम", "बद", "ला", "हर", "खुश", "ख़ुश")
CONTEXT = {"prev_any": "before", "next_any": "after", "not_prev_any": "not_before", "not_next_any": "not_after",
           "not_within": "not_within", "earlier_any": "earlier", "not_earlier_any": "not_earlier"}
EVERYTHING = {"id": "everything", "description": "converter", "rules": [], "default_level": "info", "overrides": {}}
BORROWED = {**EVERYTHING, "rules": [{"when": {"origin": ["indic"]}, "level": "off", "because": "Indic"}]}


class Report:
    def __init__(self):
        self.sections = OrderedDict()
        self.flags = defaultdict(set)  # entry id -> flags found while repairing

    def add(self, section, line):
        lines = self.sections.setdefault(section, [])
        if line not in lines:
            lines.append(line)

    def render(self):
        out = ["# v1 to v2 conversion: conflicts and choices", "", "Local file. Not committed.", ""]
        out += [f"- {name}: {len(lines)}" for name, lines in self.sections.items()]
        for name, lines in self.sections.items():
            out += ["", f"## {name} ({len(lines)})", ""] + [f"- {line}" for line in lines]
        return "\n".join(out) + "\n"


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


# ---------------------------------------------------------------- reading the sources

def split_target(text):
    """(replacement, English gloss or None, other alternatives, True if it was a slash list)."""
    gloss = None
    for inner in BRACKET.findall(text):
        if GLOSS.match(inner.strip()):
            gloss = inner.strip()
    bare = BRACKET.sub("", text).strip().strip("*").strip()
    parts = [" ".join(p.split()) for p in bare.split("/") if p.strip()]
    return (parts[0] if parts else ""), gloss, parts[1:], len(parts) > 1


def proposal(source, pos, to, origin, **more):
    """One sense of one source spelling, as some 1.x file states it."""
    base = {"source": " ".join(source.split()), "pos": pos, "to": to, "origin": origin, "pairs": [], "context": {},
            "gloss": None, "examples": [], "counterexamples": [], "flags": set(), "gender": None, "advice": None,
            "stiff": False, "homograph": False, "origin_rank": 0, "variants": [], "domain": []}
    base.update(more)
    return base


def inflects(form, base):
    """Is `form` the same words as `base`, differing only in their endings?"""
    left, right = loose(form).replace("-", " ").split(), loose(base).replace("-", " ").split()
    if len(left) != len(right):
        return False
    for a, b in zip(left, right):
        shared = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        if shared < max(1, min(len(a), len(b)) - 2):
            return False
    return True


def phrases_of(sense):
    """A draft sense may list several phrases, each with its own replacement. [[pair, ...], ...], the first one first."""
    pairs = [(a.strip(), b.strip()) for a, b in sense["replace"]]
    if sense["pos"] == "verb":  # every verb form keeps its own replacement
        return [pairs]
    groups = []
    for a, b in pairs:
        group = next((g for g in groups if inflects(a, g[0][0]) and inflects(split_target(b)[0], split_target(g[0][1])[0])), None)
        if group:
            group.append((a, b))
        else:
            groups.append([(a, b)])
    return groups


def changed_words(pair):
    """What a replacement changes: the words left after dropping those both sides begin or end with."""
    source, target = pair[0].split(), split_target(pair[1])[0].split()
    while source and target and source[0] == target[0]:
        del source[0], target[0]
    while source and target and source[-1] == target[-1]:
        del source[-1], target[-1]
    return source, target


def phrases_in(lemma, sense, seed_to):
    """The draft sense, cut into the phrases that need an entry of their own."""
    if lemma in tables.INDIC_DRAFTS:
        return [[(a.strip(), b.strip()) for a, b in sense["replace"]]]
    first, *others = phrases_of(sense)
    # "इसके अलावा → इसके अतिरिक्त" says nothing that the word "अलावा" does not, if that word is matched anywhere.
    plain = not {k for k in sense.get("when", {}) if k != "allow_gap_tokens"}
    base = changed_words(first[0])
    if not (plain and base[0] == [lemma] and (lemma in seed_to or first[0][0] == lemma)):
        return [first, *others]
    if " ".join(base[1]) in seed_to.get(lemma, ()):  # the hand-built word entry says all of it, the first phrase too
        first = None if first[0][0] != lemma else first
    groups = [g for g in others if changed_words(g[0]) != base]
    return [first, *groups] if first else groups


def from_batches(report, seed_to):
    waves = {e["lemma"]: e for e in read(WAVE_A)}
    for path in sorted(BATCHES.glob("*.json")):
        for entry in read(path):
            if entry["lemma"] in waves and waves[entry["lemma"]]["senses"] != entry["senses"]:
                report.add("wave A differs from its draft", entry["lemma"])
            waves.pop(entry["lemma"], None)
            for sense, number, pairs in ((s, n, g) for s in entry["senses"] for n, g in enumerate(phrases_in(entry["lemma"], s, seed_to))):
                source, first = pairs[0]
                if source in tables.REMOVED:
                    report.add("senses removed by an editorial decision", f"{source} → {first}: {tables.REMOVED[source]}")
                    continue
                target, gloss, more, slash = split_target(first)
                alternatives, flags = list(more), set()
                if number:
                    report.add("phrase listed inside another sense: converted with its own replacement", f"{source} → {first}")
                for text in sense.get("alternatives", []) if not number else []:
                    head, _, rest, _ = split_target(text)
                    alternatives += [head, *rest]
                if slash:
                    flags.add("slash_list")
                if sense.get("needs_review"):
                    flags.add("needs_review")
                if sense.get("inflection_gap") or sense.get("unattested_forms"):
                    flags.add("inflection_gap")
                if entry.get("gov_glossary_check"):
                    flags.add("gov_check")
                origin = ORIGINS.get(entry["origin"])
                if origin is None:
                    origin = "english" if gloss else "persian"
                    flags.add("origin_unverified")
                when = sense.get("when", {})
                context = {new: list(dict.fromkeys(when[old])) for old, new in CONTEXT.items() if when.get(old)}
                reword = lambda key: [tables.REWORDED.get(t, t) for t in sense.get(key, [])] if not number else []
                yield proposal(source, sense["pos"], [target, *alternatives], origin,
                               pairs=[(a, split_target(b)[0]) for a, b in pairs], context=context, gloss=gloss,
                               examples=reword("examples"), counterexamples=reword("counterexamples"), flags=flags,
                               stiff=entry["origin"] == "sa", homograph=bool(entry.get("indic_homograph")),
                               variants=list(entry.get("variants", [])) if source == entry["lemma"] else [],
                               domain=entry.get("domain", []))
    for lemma in waves:
        report.add("wave A entry without a draft", lemma)


def guess_pos(word, targets):
    if word.endswith("ना") and targets and targets[0].endswith("ना"):
        return "verb"
    return "noun"


def from_register(register, known, report):
    exact = set(register["exact_only"])
    pairs_of = defaultdict(list)
    for form, owner in tables.FORM_OF.items():
        if form in register["urdu_to_hindi"]:
            pairs_of[owner].append((form, split_target(register["urdu_to_hindi"][form])[0]))
    for word, suggestion in register["urdu_to_hindi"].items():
        target, gloss, more, slash = split_target(suggestion)
        if word in tables.REMOVED:
            report.add("senses removed by an editorial decision", f"{word} → {suggestion}: {tables.REMOVED[word]}")
            continue
        if word in tables.FORM_OF:
            continue
        if words(word) in known:
            offered = {words(t) for t in [target, *more]}
            if not offered & known[words(word)]["targets"]:
                report.add("register and staged draft disagree (draft or seed used)",
                           f"{word}: register `{suggestion}` / v2 `{known[words(word)]['shown']}`")
                known[words(word)]["conflict"] = True
            continue
        if word not in tables.REGISTER_ONLY:
            report.add("register word with no hand classification", f"{word} → {suggestion}")
        pos, gender, origin = tables.REGISTER_ONLY.get(word, (guess_pos(word, [target]), None, "persian"))
        flags = {"from_register"} | ({"slash_list"} if slash else set())
        yield proposal(word, pos, [target, *more], origin, gender=gender, flags=flags,
                       pairs=[(word, target), *pairs_of[word]] if word in exact or pairs_of[word] else [],
                       context={}, origin_rank=1)
    for word, suggestion in register["stiff_academic"].items():
        target, gloss, more, slash = split_target(suggestion)
        advice = None
        if "हटाएँ" in suggestion or "न गिनाएँ" in suggestion:
            target, more, advice = "", [], " ".join(suggestion.strip("()").split())
        if words(word) in known:
            known[words(word)]["stiff"] = True
            continue
        yield proposal(word, "adjective" if word.endswith(("िक", "ीय", "ित", "पूर्ण", "म")) else "noun",
                       [target, *more] if target else [], "indic", stiff=True, advice=advice,
                       flags={"from_register"} | ({"slash_list"} if slash else set()), origin_rank=1)
    for rule in register["rules"]:
        forms = rule["forms"] if isinstance(rule["forms"], dict) else {f: rule.get("preferred", "") for f in rule["forms"]}
        source, target = rule["source"], rule.get("preferred", "")
        if words(source) in known:
            shown = split_target(target)[0]
            if shown and words(shown) not in known[words(source)]["targets"]:
                report.add("register and staged draft disagree (draft or seed used)",
                           f"{source} (rule {rule['id']}): register `{target}` / v2 `{known[words(source)]['shown']}`")
                known[words(source)]["conflict"] = True
            continue
        if not target:
            report.add("register rule without a single replacement (covered by senses elsewhere)", rule["id"])
            continue
        head, gloss, more, slash = split_target(target)
        yield proposal(source, rule.get("pos", "noun").split("/")[0].replace("adverbial phrase", "adverb"),
                       [head, *more, *rule.get("alternatives", [])], "persian",
                       pairs=[(a, split_target(b)[0]) for a, b in forms.items() if words(a) == words(source)] + [
                           (a, split_target(b)[0]) for a, b in forms.items() if words(a) != words(source)],
                       flags={"from_register"}, examples=rule.get("examples", []),
                       counterexamples=rule.get("counterexamples", []), origin_rank=1)


def from_finance(register, known, report):
    for english, item in register["finance_terms_hi"].items():
        source = item.get("dev_term")
        if not source:
            continue
        target, _, more, slash = split_target(item["hi"])
        if words(source) in known:
            offered = {words(t) for t in [target, *more]}
            if not offered & known[words(source)]["targets"]:
                report.add("finance glossary and draft disagree (draft or seed used)",
                           f"{source} ({english}): glossary `{item['hi']}` / v2 `{known[words(source)]['shown']}`")
            continue
        gloss = english.split(",")[0].strip()
        flags = {"from_finance_glossary", "from_register"} | ({"slash_list"} if slash else set())
        yield proposal(source, "noun", [target, *more], "english", gloss=gloss if GLOSS.match(gloss) else None,
                       flags=flags, pairs=[(source, target)], origin_rank=2)


# ---------------------------------------------------------------- word facts

def hand_genders():
    result = {}
    for line in GENDERS.read_text(encoding="utf-8").splitlines():
        if ":" in line and not line.startswith("#"):
            gender, listed = line.split(":", 1)
            result.update({loose(w): gender.strip() for w in listed.split()})
    return result


def gender_from_forms(lemma, forms):
    """f or m, read off the plural forms a draft spells out; None when they do not say."""
    have = {strict(f) for f in forms}
    stem = strict(lemma)
    if stem + strict("ें") in have or stem + strict("एँ") in have or (
            stem[-1] in "ीि" and stem[:-1] + strict("ियाँ") in have):
        return "f"
    if stem.endswith(strict("ा")) and stem[:-1] + strict("े") in have:
        return "m"
    if stem + strict("ों") in have or stem + strict("ओं") in have or (stem[-1] in "ीि" and stem[:-1] + strict("ियों") in have):
        return "m"
    return None


def guess_gender(lemma):
    last = lemma.split()[-1]
    return "f" if last.endswith(("ी", "ि", "ता", "ट", "आहट", "इश", "मा")) else "m"


def noun_paradigm(lemma, gender, forms):
    last = lemma.split()[-1]
    if last.endswith("ू"):
        return "u_shortening"
    if gender == "f":
        if last.endswith("िया"):
            return "f_ya"
        return "f_i" if last[-1] in "ीिई" else "f_unmarked"
    if last.endswith("ा"):
        plural = lemma[:-1] + "े"
        invariant = {"क्रेता", "विक्रेता", "राजा", "पिता", "नेता", "कर्ता", "श्रोता", "अभिकर्ता", "दाता"}
        if plural in forms or lemma[:-1] + "ों" in forms:
            return "m_marked"
        if last in invariant or last.endswith(("दाता", "कर्ता")) or lemma + "ओं" in forms:
            return "m_unmarked_a"
        return "m_marked"
    return "m_unmarked"


def verb_cells(target):
    """{form: cell} for every core form of a verb or verb phrase."""
    head, _, last = target.rpartition(" ")
    if last in VERB_TABLE:
        forms = VERB_TABLE[last].split()
    elif last.endswith("ना") and len(last) > 3:
        stem = last[:-2]
        endings = ("ना", "ता", "ती", "ते", "या", "ई", "ए", "एँ", "ओ") if stem.endswith("ा") else (
            "ना", "ता", "ती", "ते", "ा", "ी", "े", "ें", "ो")
        forms = [stem + s for s in endings]
    else:
        return {}
    return {(head + " " if head else "") + form: cell for form, cell in zip(forms, VERB_CELLS)}


def target_facts(lemma, pos, forms, hand, seeds, gender=None):
    """(facts, True if the gender was guessed) for a replacement."""
    if lemma in seeds:
        return copy.deepcopy(seeds[lemma]), False
    last = lemma.split()[-1]
    if pos == "adjective" and last.endswith("ा") and len(last) > 1:
        return {"paradigm": "adj_marked"}, False
    if pos != "noun" or last in POSTPOSITIONS or (len(lemma.split()) > 1 and lemma.split()[0] in POSTPOSITIONS):
        return {"paradigm": "invariable"}, False
    gender = gender or gender_from_forms(lemma, forms) or hand.get(loose(last)) or hand.get(loose(last.rpartition("-")[2]))
    guessed = gender is None
    gender = gender or guess_gender(lemma)
    return {"paradigm": noun_paradigm(lemma, gender, forms), "gender": gender}, guessed


# ---------------------------------------------------------------- building

LATIN = dict(zip("अआइईउऊऋएऐओऔऑऍ", "a aa i ii u uu ri e ai o au o e".split()))
LATIN.update(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळ",
                 "k kh g gh ng ch chh j jh ny t th d dh n t th d dh n p ph b bh m y r l v sh sh s h l".split()))
MATRAS = dict(zip("ािीुूृेैोौॉॅ", "a i i u u ri e ai o au o e".split()))
NUKTAS = {"ज": "z", "फ": "f", "क": "q", "ख": "kh", "ग": "g", "ड": "r", "ढ": "rh"}


def slug(lemma):
    """An ASCII id that a person can read: बाज़ार -> bazar."""
    out, chars = [], strict(lemma)
    import unicodedata
    chars = unicodedata.normalize("NFD", chars)
    for i, char in enumerate(chars):
        following = chars[i + 1] if i + 1 < len(chars) else ""
        if char in LATIN:
            sound = NUKTAS[char] if following == "\u093c" and char in NUKTAS else LATIN[char]
            out.append(sound)
            after = chars[i + 2:i + 3] if following == "\u093c" else following
            if "\u0915" <= char <= "\u0939" and after and after not in MATRAS and after != "\u094d" and "\u0915" <= after <= "\u0939":
                out.append("a")
        elif char in MATRAS:
            out.append(MATRAS[char])
        elif char in "ंँ":
            out.append("n")
        elif char == "ः":
            out.append("h")
        elif char in " -":
            out.append("-")
        elif char.isascii() and char.isalnum():
            out.append(char.lower())
    return re.sub("-+", "-", "".join(out)).strip("-") or "x" + hashlib.sha256(lemma.encode()).hexdigest()[:6]


def kind_of(lemma):
    if len(words(lemma)) == 1:
        return "word"
    if "-" in lemma and lemma.split("-")[0] in PREFIXES:
        return "prefix_compound"
    return "phrase"


def gloss_of(text, origin):
    return {"text": text, "rule": "english_term" if origin in ("english", "mixed") else "rare_hindi"}


class Builder:
    def __init__(self, seeds, seed_targets, names, report):
        self.seeds, self.report, self.hand = seeds, report, hand_genders()
        self.seed_targets = seed_targets
        self.targets = copy.deepcopy(seed_targets)
        self.entries = OrderedDict((e["id"], e) for e in seeds)
        self.owner = {}  # words of a form -> (entry id, is strict, strict words)
        self.ids = set(self.entries)
        self.names = {words(n["name"]) for n in names}
        self.merged = 0
        for entry in seeds:
            self._own(entry)

    def _own(self, entry):
        for form, _ in source_forms(entry):
            self.owner.setdefault(words(form), (entry["id"], bool(entry.get("strict_nukta")), words(form, strict)))

    def _taken(self, form, is_strict):
        """The id of the entry that already has this form, or None."""
        found = self.owner.get(words(form))
        if not found or (is_strict and found[1] and found[2] != words(form, strict)):
            return None
        return found[0]

    def _target(self, lemma, pos, forms, gender=None):
        """Register a replacement once; later uses keep the first facts."""
        facts, guessed = target_facts(lemma, pos, forms, self.hand, self.seed_targets, gender)
        if lemma not in self.targets:
            self.targets[lemma] = facts
            return guessed
        old = self.targets[lemma]
        if pos == "noun" and old["paradigm"] == "invariable" and facts.get("gender") and lemma not in self.seed_targets \
                and "forms_override" not in old:
            self.targets[lemma] = facts
        elif pos == "noun" and facts.get("gender") and old.get("gender") and old["gender"] != facts["gender"]:
            self.report.add("replacement used with two genders (first kept)", f"{lemma}: {old['gender']} / {facts['gender']}")
        return guessed

    def add(self, source, group):
        """One entry from every proposal for one source spelling."""
        group = sorted(group, key=lambda p: p["origin_rank"])
        lead = group[0]
        is_strict = any(w in tables.STRICT_NUKTA for w in source.split())
        owner = self._taken(source, is_strict)
        if owner:
            self._merge(owner, source, group)
            return
        if words(source) in self.names:
            self.report.add("source is a protected name (not converted)", source)
            return
        if "/" in source:  # a slash ends a run of words, so such a spelling could never match
            self.report.add("slash in a spelling: listed with a space, the slash form is not matched", source)
            source = source.replace("/", " ")
        nouns = [p for p in group if p["pos"] == "noun"]
        verbs = [p for p in group if p["pos"] == "verb"]
        curated = list(dict.fromkeys(a for p in group for a, _ in p["pairs"])) or [source]
        entry = {"id": "", "kind": kind_of(source), "lemma": source}
        entry["origin"] = lead["origin"]
        flags = {"converted", "gender_unverified"} if nouns else {"converted"}
        for p in group:
            flags |= p["flags"]
        gender = None
        forms_override = {}
        verb_like = bool(verbs) and not nouns
        if nouns:
            noun = nouns[0]
            noun_forms = [a for p in nouns for a, _ in p["pairs"]]
            last = source.split()[-1]
            gender = noun["gender"] or gender_from_forms(source, noun_forms) or self.hand.get(loose(last)) \
                or self.hand.get(loose(last.rpartition("-")[2]))
            if not gender:
                gender = guess_gender(source)
                flags.add("gender_guessed")
            entry["paradigm"], entry["gender"] = noun_paradigm(source, gender, noun_forms), gender
            # A word the register matched exactly, or a glossary phrase, gets no guessed plural.
            if not noun["pairs"] and source in self.exact or "from_finance_glossary" in noun["flags"]:
                entry["singular_only"] = True
        elif any(p["pos"] == "adjective" for p in group) and source.endswith("ा") \
                and any(a != source and a in (source[:-1] + "े", source[:-1] + "ी") for a in curated):
            entry["paradigm"] = "adj_marked"
        else:
            entry["paradigm"] = "invariable"
        if is_strict:
            entry["strict_nukta"] = True
        if any(p["stiff"] for p in group):
            entry["origin"] = "indic"
            if source in tables.GOLDEN_CLEAN:
                self.report.add("stiff word of 1.x switched off: the golden set calls it clean (needs your ruling)", source)
            else:
                entry["stiff"] = True

        # A word the decisions list as Indic is not flagged, whatever a draft offers for it.
        if source in tables.INDIC_DRAFTS:
            entry["origin"] = "indic"
            self.report.add("draft for an Indic word (kept, off)", source)
        senses, examples, counter = [], [], []
        for p in group:
            to = []
            for rank, lemma in enumerate(p["to"]):
                lemma = " ".join(lemma.split())
                if not lemma or lemma in to or len(lemma) > 60:
                    continue
                target_forms = [b for _, b in p["pairs"]] if rank == 0 else []
                if p["pos"] == "noun" and self._target(lemma, "noun", target_forms):
                    flags.add("gender_guessed")
                elif p["pos"] != "noun":
                    self._target(lemma, p["pos"], target_forms)
                to.append(lemma)
            if p["pos"] == "verb" and to:
                forms_override.update(self._verb(p, to, forms_override) if verb_like else {})
            gender_of_target = self.targets[to[0]].get("gender") if to else None
            if p["pos"] == "noun" and gender_of_target and gender and gender_of_target != gender:
                flags.add("gender_change")
            sense = {"id": "", "pos": p["pos"], "meaning": "", "to": to}
            if p["advice"]:
                sense["advice"] = p["advice"]
            if p["gloss"]:
                sense["english_gloss"] = gloss_of(p["gloss"], entry["origin"])
            sense.update({k: v for k, v in p["context"].items() if v})
            same = next((s for s in senses if {k: v for k, v in s.items() if k not in ("id", "meaning")}
                         == {k: v for k, v in sense.items() if k not in ("id", "meaning")}), None)
            if same:
                examples += [(same, t) for t in p["examples"]]
                continue
            if not to and not p["advice"] and entry["origin"] != "indic":
                self.report.add("sense with no usable replacement", f"{source} ({p['pos']})")
                continue
            if "meaning_placeholder" not in flags:
                flags.add("meaning_placeholder")
            senses.append(sense)
            examples += [(sense, t) for t in p["examples"]]
            counter += p["counterexamples"]
        if not senses:
            return
        for number, sense in enumerate(senses, 1):
            sense["id"] = f"s{number}"
            said = sense["to"][0] if sense["to"] else "leave out"
            sense["meaning"] = f"{sense['pos']}, as {said}"[:60]
        if len(senses) > 1:
            flags.add("multi_sense")
        if forms_override:
            entry["forms_override"] = forms_override

        # Spellings and curated forms that the paradigm does not make are listed as variants.
        made = {words(f) for f, _ in source_forms(entry)}
        variants = []
        for spelling in [v for p in group for v in p["variants"]] + curated:
            if words(spelling) in made or len(spelling) > 60 or spelling == source:
                continue
            probe = {**entry, "variants": variants + [spelling]}
            variants.append(spelling)
            made = {words(f) for f, _ in source_forms(probe)}
        if entry["origin"] == "english" and nouns and source.split()[-1] in tables.ENGLISH_PLURALS and kind_of(source) == "word":
            variants.append(source + "्स")
        if variants:
            entry["variants"] = list(dict.fromkeys(variants))

        if any(p["homograph"] for p in group):
            entry["protected_senses"] = [{"meaning": "an Indic word is spelled the same"}]
        entry["senses"] = senses
        if "gov_check" in flags:
            entry["gov_glossary_note"] = "pending_manual_check"
        entry["examples"] = [{"text": t, "sense": s["id"]} for s, t in examples]
        entry["counterexamples"] = list(dict.fromkeys(counter))
        entry["review"] = {"status": "unreviewed", "flags": sorted(flags)}
        if not self._free_forms(entry):
            return
        base, number = slug(source), 2
        entry["id"] = base
        while entry["id"] in self.ids:
            entry["id"], number = f"{base}-{number}", number + 1
        self.ids.add(entry["id"])
        self.entries[entry["id"]] = entry
        self._own(entry)

    def _verb(self, p, to, have):
        """Cells for a verb sense: the replacement must supply the same cell for each source form."""
        target = self.targets[to[0]]
        if target["paradigm"] != "invariable":
            return {}
        # A cell is named after the source form, so that every sense of an entry fills the same cells.
        table = verb_cells(p["source"])
        override = target.get("forms_override", {})
        cells = {}
        for source, replacement in p["pairs"] if len(p["pairs"]) > 1 else []:
            cell = table.get(source) or "x_" + "".join(
                chr(ord("a") + b % 26) for b in hashlib.sha256(source.encode("utf-8")).digest()[:6])
            while cells.get(cell, have.get(cell, source)) != source or override.get(cell, replacement) != replacement:
                cell += "_b"
            cells[cell] = source
            override[cell] = replacement
        if cells:
            target["forms_override"] = override
        return cells

    def _free_forms(self, entry):
        """Drop the forms that another entry already has. False when nothing of the entry is left."""
        is_strict = bool(entry.get("strict_nukta"))
        if "variants" in entry:
            entry["variants"] = [v for v in entry["variants"] if not self._taken(v, is_strict) and words(v) not in self.names]
            if not entry["variants"]:
                del entry["variants"]
        for form, cell in source_forms(entry):
            other = self._taken(form, is_strict)
            if (other or words(form) in self.names) and form != entry["lemma"] and cell != "base":
                if "singular_only" not in entry and cell.startswith("pl") or cell in entry.get("forms_override", {}) \
                        or entry["paradigm"] in paradigms.GENDER or entry["paradigm"] == "u_shortening":
                    entry.setdefault("forms_override", {})[cell] = None
                    self.report.add("generated form left out because another entry has it",
                                    f"{entry['lemma']}: {form} (cell {cell}, held by {other or 'a protected name'})")
                else:
                    self.report.add("form shared with another entry", f"{entry['lemma']}: {form} ({other})")
                    return False
        return True

    def _merge(self, owner, source, group):
        """The spelling already belongs to an entry: keep that entry, and say what it does not carry."""
        self.merged += 1
        entry = self.entries[owner]
        have = {words(t) for s in entry["senses"] for t in s["to"]}
        is_seed = "converted" not in entry["review"].get("flags", ())
        for p in group:
            offered = {words(t) for t in p["to"] if t}
            if offered & have:
                continue
            where = "seed entry" if is_seed else "entry"
            self.report.add("sense not carried by the entry that owns the spelling",
                            f"{source} ({p['pos']}) → {' / '.join(p['to'])}: {where} {entry['lemma']} offers "
                            f"{' / '.join(t for s in entry['senses'] for t in s['to'])}")


# ---------------------------------------------------------------- repairs that need the whole set

def make_checker(entries, targets, profile=BORROWED):
    return Checker(Data(entries, targets, []), profile)


def purify(builder):
    """No replacement may set off an entry, repeat a word or bring a stray postposition. Drop the ones that do."""
    entries, targets, report = builder.entries, builder.targets, builder.report
    seeds = {e["id"] for e in builder.seeds}
    while True:
        checker = make_checker(entries, targets)
        bad = {}
        for lemma, facts in targets.items():
            for form in dict.fromkeys(lemma_forms(lemma, facts).values()):
                found = checker.check(form)
                if found:
                    bad[lemma] = f"contains {found[0]['found']}"
                keys = words(form)
                if any(a == b for a, b in zip(keys, keys[1:])):
                    bad[lemma] = "repeats a word"
        changed = False
        for entry in list(entries.values()):
            if entry["id"] in seeds:
                continue
            forms = [words(form) for form, _ in source_forms(entry)]
            first, last = {f[0] for f in forms} & POSTPOSITIONS, {f[-1] for f in forms} & POSTPOSITIONS
            for sense in entry["senses"]:
                offered = list(sense["to"])
                for lemma in offered:
                    key = words(lemma)
                    why = bad.get(lemma)
                    if sense["pos"] not in ("adverb", "conjunction") and (
                            (key[0] in POSTPOSITIONS and not first) or (key[-1] in POSTPOSITIONS and not last)):
                        why = why or "adds a postposition"
                    if why:
                        sense["to"].remove(lemma)
                        changed = True
                        report.add("replacement dropped: not pure or not clean",
                                   f"{entry['lemma']} → {lemma}: {why}")
                # Nothing clean is left: the word stays flagged, and the curated wording is shown as advice.
                if offered and not sense["to"]:
                    sense["advice"] = f"सुझाव हाथ से जाँचें: {' / '.join(offered)}"[:160]
                    entry["review"]["flags"] = sorted(set(entry["review"]["flags"]) | {"needs_review"})
                    report.add("suggestion kept as advice only (needs your wording)",
                               f"{entry['lemma']} ({sense['pos']}) → {' / '.join(offered)}")
        if not changed:
            return
        used = {t for e in entries.values() for s in e["senses"] for t in s["to"]}
        for lemma in [t for t in targets if t not in used]:
            del targets[lemma]


def drop_genitives(builder):
    """`ख़र्च की` is "did spend" and also "of the expense": the verb may not claim it."""
    dropped = set()
    for entry in builder.entries.values():
        if "converted" not in entry["review"].get("flags", ()) or not entry["lemma"].endswith(" करना"):
            continue
        genitive = entry["lemma"][: -len("करना")] + "की"
        override = entry.get("forms_override", {})
        for cell in [c for c, form in override.items() if form == genitive]:
            del override[cell]
            dropped.add(genitive)
            builder.report.add("verb form left out: it is also a genitive", genitive)
    for entry in builder.entries.values():  # the noun was told to leave these to the verb, which no longer takes them
        if "converted" not in entry["review"].get("flags", ()):
            continue
        for sense in entry["senses"]:
            if "not_within" in sense:
                sense["not_within"] = [p for p in sense["not_within"] if p not in dropped]
                if not sense["not_within"]:
                    del sense["not_within"]


def hold_for_ruling(builder):
    """Words the maintainer has not ruled on are kept, and switched off until then."""
    for entry in builder.entries.values():
        flags = entry["review"].get("flags", ())
        head, _, rest = entry["lemma"].partition(" ")
        if "converted" in flags and (entry["lemma"] in tables.AWAITING or (rest and head in tables.AWAITING_VERBS)):
            entry["review"]["flags"] = sorted({*flags, "awaiting_ruling"})
            builder.report.add("held for your ruling (kept, off)", entry["lemma"])


def leave_to_seeds(builder):
    """Verb forms that a hand-built noun entry already answers, as the golden set expects."""
    for entry in builder.entries.values():
        override = entry.get("forms_override", {})
        for cell, form in list(override.items()):
            if form in tables.LEFT_TO_SEEDS:
                del override[cell]
                builder.report.add("form left to the seed entry (golden set)", f"{entry['lemma']}: {form}")
        for variant in [v for v in entry.get("variants", ()) if v in tables.LEFT_TO_SEEDS]:
            entry["variants"].remove(variant)


def fit_targets(builder):
    """A replacement must supply every cell of its source: otherwise the source is listed form by form."""
    for entry in builder.entries.values():
        if "converted" not in entry["review"].get("flags", ()):
            continue
        cells = {cell for _, cell in source_forms(entry)} - set(paradigms.NOUN) - {"base"}
        lacking = False
        for sense in entry["senses"]:
            for rank, lemma in enumerate(list(sense["to"])):
                facts = builder.targets[lemma]
                have = set(lemma_forms(lemma, facts))
                if not cells - have or have == {"base"}:
                    continue
                # A verb can supply its own regular forms; an alternative that cannot is left out.
                regular = {cell: form for form, cell in verb_cells(lemma).items()}
                regular.update({cell + "_b": form for cell, form in list(regular.items())})
                if facts["paradigm"] == "invariable" and not cells - have - set(regular):
                    facts.setdefault("forms_override", {}).update({c: regular[c] for c in sorted(cells - have)})
                elif rank:
                    sense["to"].remove(lemma)
                    builder.report.add("alternative dropped: it lacks a form of the source",
                                       f"{entry['lemma']} → {lemma}")
                else:
                    lacking = True
        if lacking:
            spellings = list(dict.fromkeys(form for form, _ in source_forms(entry) if form != entry["lemma"]))
            entry.pop("forms_override", None)
            entry.pop("gender", None) if entry["paradigm"] == "invariable" else None
            entry["paradigm"] = "invariable"
            entry.pop("gender", None)
            if spellings:
                entry["variants"] = spellings
            builder.report.add("listed form by form: replacement lacks a cell", entry["lemma"])


def respect_seeds(builder, names):
    """A converted entry may not take over the text a hand-built entry was made for. Remove the ones that do."""
    seeds = {e["id"] for e in builder.seeds}
    while True:
        checker = Checker(Data(builder.entries, builder.targets, names), EVERYTHING)
        hiding = set()
        for seed in builder.seeds:
            for example in seed["examples"]:
                found = checker.check(example["text"])
                if any(f["entry"] == seed["id"] and example["sense"] in f["senses"] for f in found):
                    continue
                forms = {words(form) for form, _ in source_forms(seed)}
                for f in found:
                    if f["entry"] not in seeds and any(
                            key[i:i + len(form)] == form for form in forms
                            for key in [words(f["found"])] for i in range(len(key) - len(form) + 1)):
                        hiding.add((f["entry"], seed["lemma"], example["text"]))
        if not hiding:
            return
        for entry_id, lemma, text in sorted(hiding):
            entry = builder.entries.pop(entry_id, None)
            if entry:
                builder.report.add("converted phrase removed: it would override a seed entry",
                                   f"{entry['lemma']} → {' / '.join(t for s in entry['senses'] for t in s['to'])} "
                                   f"(overrides {lemma} in: {text})")


def examples(builder, names):
    """Every sense needs an example that matches it; a counterexample must not match the entry."""
    everything = Checker(Data(builder.entries, builder.targets, names), EVERYTHING)
    borrowed = make_checker(builder.entries, builder.targets)
    report = builder.report
    for entry in list(builder.entries.values()):
        if "converted" not in entry["review"]["flags"] if "flags" in entry["review"] else True:
            continue
        label = entry["id"]

        def works(text, sense):
            found = [f for f in everything.check(text) if f["entry"] == label]
            if not any(sense["id"] in f["senses"] for f in found):
                return False
            # Putting the replacement in must neither double a word nor set off an entry.
            for f in reversed(found):
                for option in (f["suggestion"].split(" / ") + f["alternatives"]) if f["suggestion"] else ():
                    option = option.split(" (")[0]
                    changed = text[:f["start"]] + option + text[f["end"]:]
                    keys, before = words(changed), words(text)
                    pairs = {(a, b) for a, b in zip(keys, keys[1:]) if a == b}
                    if pairs - {(a, b) for a, b in zip(before, before[1:]) if a == b}:
                        return False
                    stop = f["start"] + len(option)
                    if any(g["start"] < stop and f["start"] < g["end"] for g in borrowed.check(changed)):
                        return False
            return True

        kept = []
        for sense in entry["senses"]:
            good = [x for x in entry["examples"] if x["sense"] == sense["id"] and len(x["text"]) <= 160
                    and works(x["text"], sense)]
            if not good:
                cues = {k: sense.get(k, [None]) for k in ("earlier", "before", "after")}
                forms = [entry["lemma"]] + [f for f, _ in source_forms(entry)]
                tries = (" ".join(w for w in (early, "यहाँ", before, form, after, "देखें।") if w)
                         for form in forms for early in cues["earlier"][:2] for before in cues["before"][:3]
                         for after in cues["after"][:3])
                made = next((t.replace("#NUM", "पाँच") for t in tries if works(t.replace("#NUM", "पाँच"), sense)), None)
                if made:
                    good = [{"text": made, "sense": sense["id"]}]
                    report.add("example written by the converter", f"{entry['lemma']} {sense['id']}: {made}")
            if good:
                kept += good
            else:
                report.add("sense with no example that works (dropped)",
                           f"{entry['lemma']} {sense['id']} → {' / '.join(sense['to'])}")
        entry["examples"] = kept
        shown = {x["sense"] for x in kept}
        entry["senses"] = [s for s in entry["senses"] if s["id"] in shown]
        if not entry["senses"]:
            del builder.entries[label]
            continue
        entry["counterexamples"] = [c for c in dict.fromkeys(entry["counterexamples"]) if len(c) <= 160
                                    and not any(f["entry"] == label for f in everything.check(c))]


# ---------------------------------------------------------------- keep_as_is

def keep_as_is(register, builder, names):
    """Each protected word of 1.x: a name, an Indic fact, a profile override, or lifted by a draft. None is silent."""
    report = builder.report
    owned = {}
    for entry in builder.entries.values():
        for form, _ in source_forms(entry):
            owned.setdefault(words(form), entry)
    listed = {words(n["name"]) for n in names}
    overrides = {}
    for word in register["keep_as_is"]:
        key = words(word)
        entry = owned.get(key)
        if word in tables.EXCEPTIONS:
            if entry:
                overrides[entry["id"]] = {"level": "off", "because": "a documented exception (EDITORIAL_POLICY.md)"}
                report.add("keep_as_is: kept off by a profile override", word)
                continue
        if key in listed:
            continue
        if entry:
            if entry["origin"] != "indic":
                entry["review"]["flags"] = sorted(set(entry["review"].get("flags", [])) | {"keep_as_is_lifted"}) \
                    if "converted" in entry["review"].get("flags", ()) else entry["review"].get("flags")
                if not entry["review"]["flags"]:
                    del entry["review"]["flags"]
                report.add("keep_as_is lifted: a draft or seed entry now flags it (warning)", f"{word} ({entry['lemma']})")
            continue
        if word in tables.INDIC_KEEP:
            pos, gender = tables.INDIC_KEEP[word]
            entry = {"id": slug(word), "kind": kind_of(word), "lemma": word, "origin": "indic", "paradigm": "invariable"}
            if pos == "noun":
                entry["paradigm"], entry["gender"] = noun_paradigm(word, gender, []), gender
                entry["singular_only"] = True
            entry["senses"] = [{"id": "s1", "pos": pos, "meaning": "Indic word, kept as it is", "to": []}]
            entry["examples"] = [{"text": f"यहाँ {word} देखें।", "sense": "s1"}]
            entry["counterexamples"] = []
            entry["review"] = {"status": "unreviewed", "flags": ["converted", "from_register"]}
            while entry["id"] in builder.ids:
                entry["id"] += "-2"
            builder.ids.add(entry["id"])
            builder.entries[entry["id"]] = entry
            report.add("keep_as_is: Indic fact (off)", word)
            continue
        # A name shields its words from every longer entry, so it must not sit inside one.
        inside = next((e["lemma"] for k, e in owned.items() if len(k) > len(key)
                       and any(k[i:i + len(key)] == key for i in range(len(k) - len(key) + 1))), None)
        if inside:
            report.add("keep_as_is: not listed, as it would hide a longer entry", f"{word} (inside {inside}); no entry flags it alone")
            continue
        names.append({"name": word, "kind": "as_written"})
        listed.add(key)
        report.add("keep_as_is: protected as written (no replacement drafted)", word)
    return overrides


# ---------------------------------------------------------------- the run

def load_seeds():
    entries = [read(p) for p in sorted((ROOT / "data" / "entries").rglob("*.json"), key=lambda p: p.name)]
    seeds = [e for e in entries if "converted" not in e["review"].get("flags", ())]
    used = {t for e in seeds for s in e["senses"] for t in s["to"]}
    targets = {k: v for k, v in read(ROOT / "data" / "targets.json").items() if k in used}
    for lemma, facts in targets.items():  # drop verb cells that only converted entries used
        override = facts.get("forms_override", {})
        for cell in [c for c in override if c.startswith("x_")]:
            del override[cell]
    names = [n for n in read(ROOT / "data" / "protected_names.json")["names"] if n["kind"] != "as_written"
             or n["name"] in ("गैर-बैंकिंग", "गैरबैंकिंग")]
    return seeds, targets, names


def convert():
    report = Report()
    register = read(REGISTER)
    seeds, seed_targets, names = load_seeds()
    builder = Builder(seeds, seed_targets, names, report)
    builder.exact = set(register["exact_only"])

    known = {}

    def note(source, to, shown):
        item = known.setdefault(words(source), {"targets": set(), "shown": shown, "conflict": False, "stiff": False})
        item["targets"] |= {words(t) for t in to if t}

    for entry in seeds:
        for form, _ in source_forms(entry):
            note(form, [t for s in entry["senses"] for t in s["to"]], " / ".join(t for s in entry["senses"] for t in s["to"]))
    drafts = list(from_batches(report, {e["lemma"]: {t for s in e["senses"] for t in s["to"]} for e in seeds}))
    for p in drafts:
        for spelling in [p["source"], *p["variants"]]:
            if not (words(spelling) in known and any(words(f) == words(spelling) for e in seeds for f, _ in source_forms(e))):
                note(spelling, p["to"], p["to"][0])
        for a, b in p["pairs"][1:]:
            note(a, [b, *p["to"]], p["to"][0])
    proposals = drafts + list(from_register(register, known, report)) + list(from_finance(register, known, report))

    groups = OrderedDict()
    for p in proposals:
        key = words(p["source"], strict if any(w in tables.STRICT_NUKTA for w in p["source"].split()) else loose)
        groups.setdefault(key, []).append(p)
    # Lemmas first claim their spelling, then their forms: a phrase or word listed by name beats a generated plural.
    lemmas = {words(group[0]["source"]) for group in groups.values()}
    original = builder._taken

    for group in groups.values():
        source = group[0]["source"]
        current = words(source)
        builder._taken = lambda form, is_strict, current=current: original(form, is_strict) or (
            "a word listed on its own" if words(form) in lemmas and words(form) != current else None)
        if original(source, any(w in tables.STRICT_NUKTA for w in source.split())):
            builder._taken = original
        builder.add(source, group)
    builder._taken = original

    conflicted = {k for k, v in known.items() if v["conflict"]}
    for entry in builder.entries.values():
        if "converted" in entry["review"].get("flags", ()) and words(entry["lemma"]) in conflicted:
            entry["review"]["flags"] = sorted(set(entry["review"]["flags"]) | {"v1_conflict"})
    overrides = keep_as_is(register, builder, names)
    leave_to_seeds(builder)
    drop_genitives(builder)
    hold_for_ruling(builder)
    fit_targets(builder)
    purify(builder)
    respect_seeds(builder, names)
    examples(builder, names)
    used = {t for e in builder.entries.values() for s in e["senses"] for t in s["to"]}
    targets = {k: builder.targets[k] for k in sorted(builder.targets) if k in used}
    for lemma, facts in targets.items():
        cells = {cell for e in builder.entries.values() for s in e["senses"] if lemma in s["to"]
                 for _, cell in source_forms(e)}
        override = facts.get("forms_override", {})
        for cell in [c for c in override if c.startswith("x_") and c not in cells]:
            del override[cell]
        if "forms_override" in facts and not facts["forms_override"]:
            del facts["forms_override"]
    names = sorted(names, key=lambda n: n["name"])
    overrides = {k: v for k, v in overrides.items() if k in builder.entries}
    report.add("counts", f"spellings merged into an existing entry: {builder.merged}")
    report.add("counts", f"seed entries kept unchanged: {len(seeds)}")
    for name, options in register["context_choice_rules"].items():
        report.add("context_choice_rules (advice only, not converted)",
                   f"{name}: " + " | ".join(o["hi"] for o in options["options"]))
    return builder.entries, targets, names, overrides, report


def files(entries, targets, names, overrides):
    """{path: text} of everything the converter owns."""
    profile = load_profile("pure")
    profile["overrides"] = dict(sorted(overrides.items()))
    out = {ROOT / "data" / "entries" / i[0] / f"{i}.json": canonical(e) for i, e in entries.items()}
    out[ROOT / "data" / "targets.json"] = canonical(targets)
    out[ROOT / "data" / "protected_names.json"] = canonical({"names": names})
    out[ROOT / "profiles" / "pure.json"] = canonical(profile)
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 if data/ would change")
    args = parser.parse_args(argv)
    entries, targets, names, overrides, report = convert()
    wanted = files(entries, targets, names, overrides)
    present = set((ROOT / "data" / "entries").rglob("*.json"))
    changed = [p for p, text in wanted.items() if not p.is_file() or p.read_text(encoding="utf-8") != text]
    stale = sorted(present - set(wanted))
    if args.check:
        print(f"{len(changed)} file(s) would change, {len(stale)} would be removed")
        return 1 if changed or stale else 0
    for path in stale:
        path.unlink()
    for path, text in wanted.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(report.render(), encoding="utf-8")
    print(f"{len(entries)} entries, {sum(len(e['senses']) for e in entries.values())} senses, "
          f"{len(targets)} replacements, {len(names)} protected names")
    for name, lines in report.sections.items():
        print(f"  {name}: {len(lines)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
