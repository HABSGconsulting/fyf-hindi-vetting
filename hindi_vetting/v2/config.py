"""hindi_register.local.json: a repository's own settings. Any mistake in it is an error, never ignored.

    {
      "keep_as_is": ["बाज़ार", "एक नाम"],
      "levels": {"fund": "info", "साल": "off"},
      "extra_front_matter_fields": ["hero_text"]
    }

`keep_as_is` leaves a word, with all its forms, or a phrase alone. `levels` lowers a word, named by id or lemma.
Nothing here can raise a level.
`extra_front_matter_fields` names front-matter keys to read besides title, linkTitle, subtitle, summary and
description; their values are checked like the body.
"""
import json
from pathlib import Path

from .data import LEVELS, level_of
from .normalize import words

LOCAL_NAME = "hindi_register.local.json"
V1_KEYS = ("exact_only", "urdu_to_hindi", "stiff_academic", "rules")


class ConfigError(ValueError):
    """The message lists every problem, one a line."""


def _pairs(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise ConfigError(f"key {key!r} is given twice")
        seen[key] = value
    return seen


def load_local(path, data, profile):
    """(levels by entry id, words to keep, lines that describe what is active, extra front-matter keys)."""
    try:
        local = json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=_pairs)
    except ConfigError as error:
        raise ConfigError(f"{path}: {error}") from None
    except (OSError, ValueError) as error:
        raise ConfigError(f"{path}: cannot be read as JSON: {error}") from None
    if not isinstance(local, dict):
        raise ConfigError(f"{path}: expected an object")
    problems = []
    for key in local:
        if key in V1_KEYS:
            problems.append(f"{key!r} is a 1.x key that v2 does not read; the word belongs in data/entries")
        elif key not in ("keep_as_is", "levels", "extra_front_matter_fields"):
            problems.append(f"unknown key {key!r}; the keys are 'keep_as_is', 'levels' and 'extra_front_matter_fields'")
    keep, wanted = local.get("keep_as_is", []), local.get("levels", {})
    if not isinstance(keep, list) or not all(isinstance(w, str) and words(w) for w in keep):
        problems.append("'keep_as_is' must be a list of words")
        keep = []
    fields = local.get("extra_front_matter_fields", [])
    if not isinstance(fields, list) or not all(isinstance(f, str) and f.strip() for f in fields):
        problems.append("'extra_front_matter_fields' must be a list of non-empty strings")
        fields = []
    if not isinstance(wanted, dict):
        problems.append("'levels' must be an object of word to level")
        wanted = {}
    by_lemma = {words(entry["lemma"]): entry["id"] for entry in data.entries.values()}
    levels, notes = {}, []
    for name, level in wanted.items():
        entry_id = name if name in data.entries else by_lemma.get(words(name))
        level = "warning" if level == "warn" else level
        if entry_id is None:
            problems.append(f"'levels': no entry is called {name!r}")
        elif entry_id in levels:
            problems.append(f"'levels': {entry_id} is named twice")
        elif level not in LEVELS:
            problems.append(f"'levels': {name!r} has level {level!r}; use one of {', '.join(LEVELS)}")
        else:
            now = level_of(data.entries[entry_id], profile).level
            if LEVELS.index(level) > LEVELS.index(now):
                problems.append(f"'levels': {name!r} is {now} in profile {profile['id']}; a repository can only lower it")
            levels[entry_id] = level
            notes.append(f"{data.entries[entry_id]['lemma']} ({entry_id}): {now} -> {level}")
    if problems:
        raise ConfigError("\n".join(f"{path}: {problem}" for problem in problems))
    known = {words(s) for e in data.entries.values() for s in (e["lemma"], *e.get("variants", ()))}
    notes += [f"{w}: kept as it is" + ("" if words(w) in known else " (protected as written; no entry has this word)")
              for w in dict.fromkeys(keep)]
    fields = tuple(dict.fromkeys(f.strip() for f in fields))
    notes += [f"front matter: {name!r} is read too" for name in fields]
    return levels, tuple(dict.fromkeys(keep)), notes, fields
