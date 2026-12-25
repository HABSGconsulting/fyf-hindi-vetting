"""Load entries, targets, names and profiles, and derive each entry's level.

Facts come from data/, policy from profiles/. `level_of` is the only place where the two meet.
"""
import hashlib
import json
from collections import namedtuple
from pathlib import Path

from . import paradigms

HERE = Path(__file__).resolve().parent
LEVELS = ("off", "info", "warning", "error")
Decision = namedtuple("Decision", "level because steps")


def _root(name):
    """The folder in a checkout, or its copy inside an installed package."""
    packaged = HERE / f"_{name}"
    return packaged if packaged.is_dir() else HERE.parents[1] / name


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def canonical(value):
    """The one accepted layout of every data file."""
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


Data = namedtuple("Data", "entries targets names")


def load_data(directory=None):
    directory = Path(directory) if directory else _root("data")
    entries = {}
    # One file an entry, in a folder named after the first letter of its id.
    for path in sorted((directory / "entries").rglob("*.json"), key=lambda p: p.name):
        entry = read_json(path)
        entries[entry["id"]] = entry
    return Data(entries, read_json(directory / "targets.json"), read_json(directory / "protected_names.json")["names"])


def load_profile(name="pure"):
    """A packaged profile by name, or a profile file by path."""
    path = Path(name)
    if path.suffix != ".json":
        path = _root("profiles") / f"{name}.json"
    return read_json(path)


def schema(name):
    return read_json(_root("schema") / f"{name}.schema.json")


# ---------------------------------------------------------------- facts read off an entry

def is_homograph(entry):
    return bool(entry.get("protected_senses") or entry.get("homographs"))


def fingerprint(entry, targets):
    """Digest of what an approval covers: the entry's facts and the forms and gender of its targets."""
    facts = {key: value for key, value in entry.items() if key != "review"}
    used = {lemma: targets.get(lemma) for sense in entry["senses"] for lemma in sense["to"]}
    text = json.dumps([facts, used], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def ceiling(entry):
    """(highest level any profile may give, reason). Not configurable."""
    review = entry["review"]
    if review["status"] != "approved" or not review.get("gender_checked") or not review.get("senses_checked"):
        return "warning", "no approval on record for its gender and senses"
    if is_homograph(entry):
        return "warning", "it is a homograph"
    if len(entry["senses"]) > 1:
        return "warning", "it has several senses"
    return "error", ""


def _holds(when, entry):
    facts = {"origin": entry["origin"], "kind": entry["kind"], "review": entry["review"]["status"],
             "gov_glossary_note": entry.get("gov_glossary_note")}
    flags = {"homograph": is_homograph(entry), "multi_sense": len(entry["senses"]) > 1, "stiff": entry.get("stiff", False),
             "awaiting_ruling": "awaiting_ruling" in entry["review"].get("flags", ())}
    return all(flags[key] == wanted if key in flags else facts[key] in wanted for key, wanted in when.items())


def lower(a, b):
    return a if LEVELS.index(a) <= LEVELS.index(b) else b


def level_of(entry, profile, local=None):
    """Decision for one entry: its level, the reason, and every step on the way."""
    level, because, steps = profile["default_level"], "no rule applies, so the profile's default does", []
    for number, rule in enumerate(profile["rules"], 1):
        if _holds(rule["when"], entry):
            level, because = rule["level"], rule["because"]
            steps.append(f"rule {number} of profile {profile['id']}: {level}, because {because}")
            break
    else:
        steps.append(f"default of profile {profile['id']}: {level}")
    override = profile["overrides"].get(entry["id"])
    if override:
        level, because = override["level"], override["because"]
        steps.append(f"override in profile {profile['id']}: {level}, because {because}")
    top, reason = ceiling(entry)
    if lower(level, top) != level:
        level, because = top, reason
        steps.append(f"ceiling: {top}, because {reason}")
    if local and entry["id"] in local:
        level, because = lower(level, local[entry["id"]]), "lowered by the local configuration"
        steps.append(f"local configuration: {level}")
    return Decision(level, because, steps)


# ---------------------------------------------------------------- forms

def lemma_forms(lemma, facts):
    return paradigms.forms(lemma, facts["paradigm"], facts.get("gender"), facts.get("singular_only", False),
                           facts.get("forms_override"))


ENGLISH_PLURAL = ("्स", "ज़")  # फंड्स, कंपनीज़


def is_english_plural(entry, spelling):
    """Is this listed variant another listed spelling with the English plural ending?"""
    others = {entry["lemma"], *entry.get("variants", ())}
    return entry["origin"] == "english" and any(
        spelling.endswith(ending) and spelling[:-len(ending)] in others for ending in ENGLISH_PLURAL)


def source_forms(entry):
    """[(form, cell)] for the lemma and its variants. A prefix compound is also written open and closed."""
    result = []
    for spelling in (entry["lemma"], *entry.get("variants", ())):
        if is_english_plural(entry, spelling):  # always plural, and takes no Hindi ending
            result += [(spelling, "pl_dir"), (spelling, "pl_obl")]
            continue
        # An override is spelled out for the lemma only; a variant uses the paradigm.
        facts = entry if spelling == entry["lemma"] else {k: v for k, v in entry.items() if k != "forms_override"}
        for cell, form in lemma_forms(spelling, facts).items():
            result.append((form, cell))
            if entry["kind"] == "prefix_compound" and "-" in form:
                result += [(form.replace("-", " ", 1), cell), (form.replace("-", "", 1), cell)]
    return result


def target_form(lemma, targets, cells, oblique=False):
    """The target in the best of `cells`, and its other possible forms."""
    facts = targets[lemma]
    forms = lemma_forms(lemma, facts)
    if facts["paradigm"] == "invariable" and "forms_override" not in facts:
        return lemma, []
    ordered = sorted(cells, key=lambda cell: cell.endswith("_obl") != oblique)
    found = list(dict.fromkeys(forms[cell] for cell in ordered if cell in forms)) or [lemma]
    return found[0], found[1:]
