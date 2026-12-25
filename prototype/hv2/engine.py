"""Prototype: one data model, one matcher. Not shipped with the package.

An entry is written once. Every surface form is generated from a named paradigm and compiled into one
index, so nothing is guessed at match time.
"""
import json
import re
import unicodedata
from pathlib import Path

LEVELS = ("off", "info", "warning", "error")

# Each paradigm gives (direct singular, direct plural, oblique singular, oblique plural).
# (letters to strip, endings to add)
PARADIGMS = {
    "m_aa": (1, ("ा", "े", "े", "ों")),           # इरादा
    "m": (0, ("", "", "", "ों")),                  # साल
    "f": (0, ("", "ें", "", "ों")),                 # किताब
    "f_ii": (1, ("ी", "ियाँ", "ी", "ियों")),        # गलती
    "m_ii": (1, ("ी", "ी", "ी", "ियों")),           # आदमी
    "f_aa": (0, ("", "एँ", "", "ओं")),              # सज़ा
    "invariant": (0, ("", "", "", "")),
}
GENDER = {"m_aa": "m", "m": "m", "m_ii": "m", "f": "f", "f_ii": "f", "f_aa": "f"}


def forms(lemma, paradigm):
    strip, endings = PARADIGMS[paradigm]
    stem = lemma[: len(lemma) - strip] if strip else lemma
    return tuple(stem + ending for ending in endings)


# ---------------------------------------------------------------- normalisation

IGNORED = "\u200c\u200d\u00ad\ufeff"
# A half nasal before a stop of its own group is the same spelling as an anusvara (अन्त = अंत).
HALF_NASAL = re.compile("ङ्(?=[कखगघ])|ञ्(?=[चछजझ])|ण्(?=[टठडढ])|न्(?=[तथदध])|म्(?=[पफबभ])")
NUKTA_KEEPERS = "डढ"  # ड़ and ढ़ are different letters


def key(word):
    """The matching key of one word. The original text is never changed."""
    word = unicodedata.normalize("NFD", word)
    word = "".join(c for c in word if c not in IGNORED)
    word = re.sub(f"(?<![{NUKTA_KEEPERS}])\u093c", "", word)
    word = HALF_NASAL.sub("ं", word).replace("ँ", "ं")
    return unicodedata.normalize("NFC", word)


TOKEN = re.compile(f"[\u0900-\u0963\u0966-\u097f{IGNORED}]+")


# ---------------------------------------------------------------- what is prose

def _blank(match):
    return re.sub(r"[^\n]", " ", match.group(0))


MASKS = (
    re.compile(r"\A\ufeff?(---|\+\+\+)[ \t]*\r?\n.*?\n\1[ \t]*(?=\r?\n|\Z)", re.S),  # closed front matter only
    re.compile(r"^(```|~~~).*?^\1[^\n]*", re.S | re.M),
    re.compile(r"<!--.*?-->", re.S),
    re.compile(r"`[^`\n]+`"),
    re.compile(r"(?<=\])\((?:[^()\n]|\([^()\n]*\))*\)"),  # link and image targets, relative ones too
    re.compile(r"^\s*\[[^\]]+\]:\s*\S+", re.M),
    re.compile(r"https?://\S+"),
    re.compile(r"<[^<>\n]+>"),
)
WAIVER = re.compile(r"<!--\s*hindi-ok:\s*(.*?)\s*-->")


def prose(text):
    """`text` with everything that is not prose blanked, keeping every offset."""
    for mask in MASKS:
        text = mask.sub(_blank, text)
    return text


# ---------------------------------------------------------------- compile

def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def validate(entries):
    errors, seen, owner = [], set(), {}
    for entry in entries:
        label = entry.get("id", "?")
        if label in seen:
            errors.append(f"{label}: duplicate id")
        seen.add(label)
        if entry.get("paradigm") not in PARADIGMS:
            errors.append(f"{label}: unknown paradigm")
            continue
        if not entry.get("senses"):
            errors.append(f"{label}: no sense")
        for sense in entry.get("senses", []):
            if not sense.get("to"):
                errors.append(f"{label}: sense without a replacement")
            for target in sense.get("to", []):
                if target.get("paradigm") not in PARADIGMS:
                    errors.append(f"{label}: replacement with unknown paradigm")
        if entry.get("level") not in LEVELS:
            errors.append(f"{label}: unknown level")
        if entry.get("level") == "error" and len(entry.get("senses", [])) > 1:
            errors.append(f"{label}: a word with several senses cannot be an error")
        for spelling in [entry["lemma"], *entry.get("variants", [])]:
            for form in forms(spelling, entry["paradigm"]):
                other = owner.setdefault(key(form), label)
                if other != label:
                    errors.append(f"{label}: form {form!r} also belongs to {other}")
    words = set(owner)
    for entry in entries:
        for sense in entry.get("senses", []):
            for target in sense.get("to", []):
                for part in target.get("lemma", "").split():
                    if key(part) in words:
                        errors.append(f"{entry['id']}: replacement {part!r} is itself flagged")
    return sorted(set(errors))


def compile_index(entries, profile=None):
    """{first word key: [(word keys, entry, grammatical cells)]}, longest first."""
    profile = profile or {}
    allow = {key(w) for w in profile.get("allow", [])}
    index = {}
    for entry in entries:
        level = profile.get("levels", {}).get(entry["id"], entry["level"])
        if entry.get("status") != "approved" or level == "off":
            continue
        cells = {}
        for spelling in [entry["lemma"], *entry.get("variants", [])]:
            for cell, form in enumerate(forms(spelling, entry["paradigm"])):
                cells.setdefault(tuple(key(w) for w in form.split()), set()).add(cell)
        for words, found in cells.items():
            if not allow.intersection(words):
                index.setdefault(words[0], []).append((words, {**entry, "level": level}, found))
    for bucket in index.values():
        bucket.sort(key=lambda item: -len(item[0]))
    protected = [tuple(key(w) for w in p.split()) for e in entries for p in e.get("protect", [])]
    protected += [tuple(key(w) for w in p.split()) for p in profile.get("protect", [])]
    return index, protected


# ---------------------------------------------------------------- match

def _suggest(entry, sense, cells):
    options, safe = [], True
    for target in sense["to"]:
        declined = {forms(target["lemma"], target["paradigm"])[cell] for cell in cells}
        options += sorted(declined)
        same_gender = GENDER.get(entry["paradigm"]) == GENDER.get(target["paradigm"])
        safe = safe and len(declined) == 1 and same_gender
    return list(dict.fromkeys(options)), safe and len(sense["to"]) == 1


def check(text, compiled):
    index, protected = compiled
    masked = prose(text)
    findings, waived = [], set()
    for number, (line, original) in enumerate(zip(masked.split("\n"), text.split("\n")), 1):
        waivers = {key(w.strip()) for group in WAIVER.findall(original) for w in group.split(",")}
        if waivers and not line.strip():  # a waiver on its own line covers the next line
            waived = waivers
            continue
        waivers |= waived
        waived = set()
        matches = list(TOKEN.finditer(line))
        words = [key(m.group(0)) for m in matches]
        # Only spaces may separate the words of a phrase.
        joined = [not line[a.end():b.start()].strip(" \t\u00a0-") for a, b in zip(matches, matches[1:])]
        locked = set()
        for parts in protected:
            for start in range(len(words) - len(parts) + 1):
                if tuple(words[start:start + len(parts)]) == parts:
                    locked.update(range(start, start + len(parts)))
        position = 0
        while position < len(words):
            for parts, entry, cells in index.get(words[position], ()):
                end = position + len(parts)
                if tuple(words[position:end]) != parts or locked.intersection(range(position, end)):
                    continue
                if not all(joined[position:end - 1]) or words[position] in waivers:
                    continue
                chosen = [s for s in entry["senses"] if _cued(s, words)] or entry["senses"]
                options, safe = [], len(chosen) == 1
                for sense in chosen:
                    more, sense_safe = _suggest(entry, sense, cells)
                    options += more
                    safe = safe and sense_safe
                start, stop = matches[position].start(), matches[end - 1].end()
                findings.append({
                    "line": number, "column": start + 1, "end_column": stop + 1,
                    "found": original[start:stop], "entry": entry["id"], "level": entry["level"],
                    "senses": [s["meaning"] for s in chosen],
                    "suggestions": list(dict.fromkeys(options)),
                    "safe_to_auto_fix": safe,
                    "agreement": "" if all(
                        GENDER.get(entry["paradigm"]) == GENDER.get(t["paradigm"]) for s in chosen for t in s["to"]
                    ) else "gender changes: check the words around it",
                })
                position = end - 1
                break
            position += 1
    return findings


def _cued(sense, words):
    cues = sense.get("cues", [])
    return bool(cues) and any(key(c) in words for c in cues)


# ---------------------------------------------------------------- backward compatibility

def export_legacy(entries):
    """The 1.x register shape, generated, so consumers that read it keep working."""
    flat, exact = {}, []
    for entry in entries:
        if entry.get("status") != "approved" or entry["level"] != "error":
            continue
        sense = entry["senses"][0]
        for spelling in [entry["lemma"], *entry.get("variants", [])]:
            for cell, form in enumerate(forms(spelling, entry["paradigm"])):
                target = sense["to"][0]
                flat.setdefault(form, forms(target["lemma"], target["paradigm"])[cell])
                exact.append(form)
    exact = sorted({w for w in exact if " " not in w})
    return {"version": "generated", "schema_version": 1, "urdu_to_hindi": flat, "exact_only": exact,
            "keep_as_is": [], "rules": []}
