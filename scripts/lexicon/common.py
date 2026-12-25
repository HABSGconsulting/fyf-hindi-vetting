"""Shared helpers for the v1.10 lexicon pipeline. Standard library only."""
import functools
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".cache"
STAGING = ROOT / "staging"
BATCHES = STAGING / "batches"
DATA = Path(__file__).resolve().parent / "data"
sys.path.insert(0, str(ROOT))

from hindi_vetting.schema import folded  # noqa: E402

# Danda and hyphen separate tokens; digits are kept so "followed by a number" can be tested.
TOKEN = re.compile(r"[\u0900-\u0963\u0966-\u097f\u200c\u200d]+|[A-Za-z]+|[0-9]+")
DEVANAGARI = re.compile(r"[\u0900-\u097f]")
GAP_TOKENS = ["ही", "भी", "नहीं", "तो"]
SUFFIXES = ["ियाँ", "ियों", "ओं", "एँ", "ों", "ें", "े", "ी", "ा"]


def read_json(path, default=None):
    path = Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else default


def write_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


@functools.lru_cache(maxsize=1 << 17)
def _tokens(text):
    return tuple(TOKEN.findall(folded(text)))


def tokens(text):
    return list(_tokens(text))


def word_list(name):
    """Lines of `origin: word word word`; returns {folded word: origin}."""
    result = {}
    for line in (DATA / name).read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].strip()
        if line:
            origin, words = line.split(":", 1)
            result.update({folded(word): origin.strip() for word in words.split()})
    return result


def policy_groups():
    """The keep_as_is audit tables in EDITORIAL_POLICY.md as {group: [entries]}."""
    groups, current = {}, None
    for line in (ROOT / "EDITORIAL_POLICY.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("### "):
            current = line[4:].strip()
        row = re.match(r"\|\s*\d+\s*\|\s*(.+?)\s*\|", line)
        if current and row:
            groups.setdefault(current, []).append(row.group(1))
    return groups


@functools.lru_cache(maxsize=None)  # a 170 MB file; callers must not change the result
def kaikki_origins(path=None):
    """(loan, indic) from a Kaikki/wiktextract Hindi JSONL file. Glosses and examples are never read."""
    path = Path(path or CACHE / "kaikki-hi.jsonl")
    loan, indic = {}, {}
    if not path.is_file():
        return loan, indic
    # The extraction is saved beside the source (never committed: Wiktionary data is CC BY-SA).
    saved, stamp = path.with_suffix(".origins.json"), [path.stat().st_size, path.stat().st_mtime_ns]
    if saved.is_file():
        data = json.loads(saved.read_text(encoding="utf-8"))
        if data.get("source") == stamp:
            return data["loan"], data["indic"]
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            entry = json.loads(line)
            for template in entry.get("etymology_templates", []):
                if template.get("name") not in ("inh", "inh+", "bor", "bor+", "lbor", "der", "der+", "slb"):
                    continue
                code = str(template.get("args", {}).get("2", ""))
                word = folded(entry.get("word", ""))
                if code.split("-")[0] in ("fa", "ar", "ur", "tr", "trk", "ota", "chg", "en"):
                    loan.setdefault(word, code)
                elif code.startswith(("sa", "pra", "inc", "pi")):
                    indic.setdefault(word, code)
    saved.write_text(json.dumps({"source": stamp, "loan": loan, "indic": indic}, ensure_ascii=False), encoding="utf-8")
    return loan, indic


def origin_indexes():
    """loan_origins and indic_origins as {word: (origin, evidence)}; later evidence does not override."""
    loan, indic = {}, {}

    def add(target, words, evidence):
        for word, origin in words.items():
            target.setdefault(word, (origin, evidence))

    kaikki_loan, kaikki_indic = kaikki_origins()
    add(loan, kaikki_loan, "kaikki")
    add(indic, kaikki_indic, "kaikki")
    for word, info in read_json(ROOT / "hindi_vetting/etymology_cache.json", {}).items():
        if info.get("class") == "foreign":
            add(loan, {folded(word): info.get("origin") or "foreign"}, "etymology_cache")
        elif info.get("class") == "native":
            add(indic, {folded(word): info.get("origin") or "native"}, "etymology_cache")
    add(indic, word_list("indic_words.txt"), "editorial-unverified")
    add(loan, word_list("loan_words.txt"), "editorial-unverified")
    groups = policy_groups()
    for entry in groups.get("English (Latin or Devanagari)", []):
        if " " not in entry and "-" not in entry:
            add(loan, {folded(entry): "en"}, "keep-audit")
    for entry in groups.get("Urdu / Persian / Arabic / Turkic", []):
        add(loan, {folded(entry): "ur"}, "keep-audit")
    register = read_json(ROOT / "hindi_vetting/hindi_register.json")
    for key in register["urdu_to_hindi"]:
        parts = tokens(key.strip("* "))
        if len(parts) == 1 and parts[0] not in indic:
            add(loan, {parts[0]: "unspecified"}, "register-source")
    for word in word_list("exceptions.txt"):
        loan.pop(word, None)
    for word in list(loan):
        if word in indic and loan[word][1] in ("register-source", "keep-audit"):
            del loan[word]
    return loan, indic


def loan_hit(token, loan, indic):
    """The loanword a token is (or inflects), else None."""
    token = folded(token)
    if token in indic:
        return None
    if token in loan:
        return token
    for suffix in SUFFIXES:
        if token.endswith(suffix) and len(token) - len(suffix) >= 2:
            stem = token[: -len(suffix)]
            for candidate in (stem, stem + "ा"):
                if candidate in loan and candidate not in indic:
                    return candidate
    return None
