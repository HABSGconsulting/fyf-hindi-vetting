"""Every rule that data/ and profiles/ must keep. `python -m hindi_vetting.v2 --validate` exits 1 on any problem.

Run it unpiped: the exit status is the gate.
"""
import re
from pathlib import Path

from . import jsonschema, paradigms
from .agreement import POSTPOSITIONS
from .data import (Data, _root, canonical, ceiling, fingerprint, lemma_forms, level_of, load_data,
                   read_json, schema, source_forms)
from .matcher import Checker
from .normalize import DISTINCT_CHANDRABINDU, loose, strict, words

# Every entry switched on, so that an entry the shipped profile leaves off is tested too.
EVERYTHING = {"id": "everything", "description": "validator", "rules": [], "default_level": "info", "overrides": {}}
# What no replacement may contain: any word the data calls borrowed, whatever its level.
BORROWED = {**EVERYTHING, "id": "borrowed",
            "rules": [{"when": {"origin": ["indic"]}, "level": "off", "because": "Indic"}]}
PRIVATE = re.compile(r"https?:|www\.|\.hi\.md|\.md\b|content/|seen_in|fyf|habsg", re.I)


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)


def _paradigm(label, lemma, facts):
    paradigm, gender = facts["paradigm"], facts.get("gender")
    if not paradigms.ENDINGS[paradigm](lemma):
        yield f"{label}: {lemma!r} does not end as {paradigm} words do"
    fixed = paradigms.GENDER.get(paradigm)
    if fixed and gender != fixed:
        yield f"{label}: paradigm {paradigm} needs gender {fixed}"
    if paradigm == "u_shortening" and not gender:
        yield f"{label}: paradigm u_shortening needs a gender"
    if paradigm in ("invariable", "adj_marked") and gender:
        yield f"{label}: paradigm {paradigm} has no gender"
    if facts.get("singular_only") and paradigm in ("invariable", "adj_marked"):
        yield f"{label}: singular_only needs a noun paradigm"


def _entry(entry, data):
    """Problems that one entry shows on its own."""
    label, senses = entry["id"], entry["senses"]
    yield from _paradigm(label, entry["lemma"], entry)
    if entry["kind"] == "prefix_compound" and "-" not in entry["lemma"]:
        yield f"{label}: a prefix compound is written with its hyphen"
    if entry["kind"] == "phrase" and len(words(entry["lemma"])) < 2:
        yield f"{label}: a phrase has two words or more"
    if entry["kind"] == "word" and len(words(entry["lemma"])) != 1:
        yield f"{label}: a word has no space or hyphen"
    if entry.get("strict_nukta") and all(strict(form) == loose(form) for form, _ in source_forms(entry)):
        yield f"{label}: strict_nukta on a word without a nukta"
    ids = [sense["id"] for sense in senses]
    if len(ids) != len(set(ids)):
        yield f"{label}: repeated sense id"
    for sense in senses:
        name = f"{label}.{sense['id']}"
        if not sense["to"] and entry["origin"] != "indic" and not sense.get("advice"):
            yield f"{name}: no replacement"
        if sense["pos"] == "noun" and not entry.get("gender"):
            yield f"{name}: a noun needs a gender"
        gloss = sense.get("english_gloss") or entry.get("english_gloss")
        if gloss and (gloss["rule"] == "english_term") != (entry["origin"] in ("english", "mixed")):
            yield f"{name}: gloss rule {gloss['rule']} does not fit origin {entry['origin']}"
        for lemma in sense["to"]:
            if lemma not in data.targets:
                yield f"{name}: {lemma!r} is not in targets.json"
                continue
            cells = lemma_forms(lemma, data.targets[lemma])
            missing = {cell for _, cell in source_forms(entry)} - set(cells) - set(paradigms.NOUN) - {"base"}
            if missing and set(cells) != {"base"}:
                yield f"{name}: target {lemma!r} lacks the form {', '.join(sorted(missing))}"
    review = entry["review"]
    if review["status"] == "approved":
        if not (review.get("by") and review.get("on") and review.get("gender_checked") and review.get("senses_checked")):
            yield f"{label}: an approval needs by, on, gender_checked and senses_checked"
        if review.get("fingerprint") != fingerprint(entry, data.targets):
            yield f"{label}: the facts changed since the approval, or its fingerprint is missing; review it again"
    elif review["status"] == "unreviewed" and set(review) - {"status", "flags"}:
        yield f"{label}: an unreviewed entry carries no review details"
    for other in entry.get("homographs", ()):
        if other not in data.entries or label not in data.entries[other].get("homographs", ()):
            yield f"{label}: homograph {other!r} does not name it back"
    if entry["lemma"] in entry.get("variants", ()):
        yield f"{label}: the lemma is repeated as a variant"


def _collisions(data):
    owners = {}
    names = {words(name["name"]) for name in data.names}
    pairs = tuple(DISTINCT_CHANDRABINDU) + tuple(w.replace("ँ", "ं") for w in DISTINCT_CHANDRABINDU)
    for entry in data.entries.values():
        for form in sorted({form for form, _ in source_forms(entry)}):
            key = words(form)
            if key in names:
                yield f"{entry['id']}: form {form!r} is a protected name, so it can never match"
            if any(word.startswith(pairs) for word in key):
                yield f"{entry['id']}: form {form!r} is one of two words that only the chandrabindu separates"
            exact = words(form, strict)
            for other, other_exact, other_form in owners.setdefault(key, []):
                if other["id"] == entry["id"] or entry["id"] in other.get("homographs", ()):
                    continue
                # Two spellings kept apart by the nukta are different words only if both sides insist on it.
                if entry.get("strict_nukta") and other.get("strict_nukta") and exact != other_exact:
                    continue
                yield f"{entry['id']}: form {form!r} also belongs to {other['id']} ({other_form!r})"
            owners[key].append((entry, exact, form))


def _doubled(keys):
    return {(a, b) for a, b in zip(keys, keys[1:]) if a == b}


SELF_CONTAINED = ("adverb", "conjunction")


def _purity(data):
    """No replacement may set off another entry, repeat a word or bring a stray postposition."""
    checker = Checker(Data(data.entries, data.targets, []), BORROWED)
    used = {lemma for entry in data.entries.values() for sense in entry["senses"] for lemma in sense["to"]}
    for lemma in sorted(set(data.targets) - used):
        yield f"targets.json: {lemma!r} is not used"
    for lemma, facts in data.targets.items():
        for form in dict.fromkeys(lemma_forms(lemma, facts).values()):
            for finding in checker.check(form):
                yield f"targets.json: {form!r} contains {finding['found']!r}, which {finding['entry']} flags"
            if _doubled(words(form)):
                yield f"targets.json: {form!r} repeats a word"
    for entry in data.entries.values():
        first = {words(form)[0] for form, _ in source_forms(entry)} & POSTPOSITIONS
        last = {words(form)[-1] for form, _ in source_forms(entry)} & POSTPOSITIONS
        # An adverbial or joining phrase carries its own postposition: आख़िर -> अंत में.
        checked = [s for s in entry["senses"] if s["pos"] not in SELF_CONTAINED]
        for lemma in (lemma for sense in checked for lemma in sense["to"]):
            key = words(lemma)
            if (key[0] in POSTPOSITIONS and not first) or (key[-1] in POSTPOSITIONS and not last):
                yield f"{entry['id']}: replacement {lemma!r} adds a postposition"


def _examples(data):
    checker = Checker(data, EVERYTHING)
    borrowed = Checker(data, BORROWED)
    for entry in data.entries.values():
        label = entry["id"]
        shown = {example["sense"] for example in entry["examples"]}
        for sense in entry["senses"]:
            if sense["id"] not in shown:
                yield f"{label}: sense {sense['id']!r} has no example"
        for example in entry["examples"]:
            text, found = example["text"], [f for f in checker.check(example["text"]) if f["entry"] == label]
            if not any(example["sense"] in f["senses"] for f in found):
                yield f"{label}: example does not match sense {example['sense']!r}: {text!r}"
                continue
            for f in reversed(found):
                for option in (f["suggestion"].split(" / ") + f["alternatives"]) if f["suggestion"] else ():
                    option = option.split(" (")[0]
                    changed = text[:f["start"]] + option + text[f["end"]:]
                    if _doubled(words(changed)) - _doubled(words(text)):
                        yield f"{label}: {option!r} doubles a word in {text!r}"
                    stop = f["start"] + len(option)
                    for again in borrowed.check(changed):
                        if again["start"] < stop and f["start"] < again["end"]:
                            yield f"{label}: {option!r} sets off {again['entry']} in {text!r}"
        for text in entry["counterexamples"]:
            if any(f["entry"] == label for f in checker.check(text)):
                yield f"{label}: counterexample matches: {text!r}"


def _profile(profile, data):
    label = f"profile {profile['id']}"
    for entry_id in profile["overrides"]:
        if entry_id not in data.entries:
            yield f"{label}: override for unknown entry {entry_id!r}"
    for entry in data.entries.values():
        decision, (top, reason) = level_of(entry, profile), ceiling(entry)
        if any(step.startswith("ceiling") for step in decision.steps):
            yield f"{label}: {entry['id']} may be at most {top}: {reason}"


def _files(directory):
    """Schema and layout of every file. The later checks need these to hold."""
    entries = directory / "entries"
    for path in sorted(directory.rglob("*")):
        if path.is_file() and entries not in path.parents and path.name not in ("targets.json", "protected_names.json"):
            yield f"{path.name}: unexpected file"
    if not any(entries.rglob("*.json")):
        yield "entries: no entry found"
    files = sorted(p for p in entries.rglob("*") if p.is_file())
    for path in files:
        if path.parent.parent != entries or path.parent.name != path.name[0]:
            yield f"{path.name}: an entry lives in entries/<first letter of its id>/"
    ids = [p.name for p in files]
    for name in sorted({n for n in ids if ids.count(n) > 1}):
        yield f"{name}: the id is used twice"
    kinds = [(p, "entry") for p in files]
    kinds += [(directory / "targets.json", "target"), (directory / "protected_names.json", "protected_names")]
    for path, kind in kinds:
        yield from check_file(path, kind)


def check_file(path, kind):
    try:
        value = read_json(path)
    except (OSError, ValueError) as error:
        yield f"{path.name}: cannot be read: {error}"
        return
    problems = jsonschema.check(value, schema(kind))
    yield from (f"{path.name}: {problem}" for problem in problems)
    if kind == "entry" and not problems and path.name != value["id"] + ".json":
        yield f"{path.name}: the file name must be the id, {value['id']!r}"
    if path.read_text(encoding="utf-8") != canonical(value):
        yield f"{path.name}: not in the canonical layout (2-space JSON, as data.canonical writes it)"
    if kind != "profile":
        for text in _strings(value):
            if PRIVATE.search(text):
                yield f"{path.name}: looks like a path, link or private name: {text!r}"


def validate(directory=None, profiles=None):
    """Every problem found, as a sorted list. An empty list is the only pass."""
    directory = Path(directory) if directory else _root("data")
    profiles = Path(profiles) if profiles else _root("profiles")
    out = list(_files(directory))
    profile_files = sorted(profiles.glob("*.json"))
    for path in profile_files:
        out += check_file(path, "profile")
    if out:
        return sorted(set(out))
    data = load_data(directory)
    names = [words(name["name"]) for name in data.names]
    out += [f"protected_names.json: {' '.join(n)!r} is listed twice" for i, n in enumerate(names) if n in names[:i]]
    for lemma, facts in data.targets.items():
        out += _paradigm("targets.json", lemma, facts)
    for entry in data.entries.values():
        out += _entry(entry, data)
    if out:
        return sorted(set(out))
    for check in (_collisions, _purity, _examples):
        out += check(data)
    for path in profile_files:
        out += _profile(read_json(path), data)
    return sorted(set(out))
