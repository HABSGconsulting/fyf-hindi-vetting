#!/usr/bin/env python3
"""Look up every queued English term in the OCR-derived CSTT terms (padkosh).

Levels: exact (same English string), normalized (case, hyphens, spaces, brackets, plural, spelling),
substring (the term occurs inside a longer headword; a lead only). The source is OCR: every Hindi
word taken from it needs a spelling check, and the subject must be checked by a person.
"""
import re
import sqlite3

from common import BATCHES, CACHE, STAGING, folded, read_json, write_json


def load(path):
    database = sqlite3.connect(":memory:")
    sql = path.read_text(encoding="utf-8")
    for table in ("domains", "terms", "translations"):
        blocks = re.findall(rf"^INSERT INTO {table} \(([^)]*)\) VALUES\n(.*?\));$", sql, re.M | re.S)
        database.execute(f"CREATE TABLE {table} ({blocks[0][0]})")
        for columns, values in blocks:
            database.execute(f"INSERT INTO {table} ({columns}) VALUES {values}")
    return database


def normalize(term):
    term = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", term.lower())
    words = re.sub(r"[^a-z0-9]+", " ", term).split()
    result = []
    for word in words:
        word = word.replace("isation", "ization").replace("ise", "ize") if len(word) > 5 else word
        if len(word) > 4 and word.endswith("ies"):
            word = word[:-3] + "y"
        elif len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        result.append(word)
    return " ".join(result)


# The glossaries carry no law, banking or tax subject. "humanities" is the unsorted social-science glossary.
RELEVANT = {"commerce", "economics", "accountancy", "administration", "political-science"}
GENERAL = {"humanities"}


def index():
    database = load(CACHE / "padkosh_seed.sql")
    columns = [row[1] for row in database.execute("PRAGMA table_info(translations)")]
    term_column = next(c for c in columns if "term" in c)
    text_column = next(c for c in columns if c in ("text", "hi", "value", "word"))
    subjects = dict(database.execute("SELECT id, slug FROM domains"))
    hindi = {}
    for term_id, text in database.execute(f"SELECT {term_column}, {text_column} FROM translations"):
        hindi.setdefault(term_id, []).append(text)
    exact, normal = {}, {}
    for term_id, english, domain in database.execute("SELECT id, en, domain_id FROM terms"):
        rows = [(subjects.get(domain, "?"), text) for text in hindi.get(term_id, [])]
        exact.setdefault(english, []).extend(rows)
        normal.setdefault(normalize(english), []).extend(rows)
    return exact, normal


def look(english, exact, normal):
    """(level, [(subject, hindi)]) with money, law and government subjects first."""
    key = normalize(english)
    if english in exact or key in normal:
        level, rows = ("exact", exact[english]) if english in exact else ("normalized", normal[key])
    else:
        rows = [r for other, found in normal.items() if f" {key} " in f" {other} " for r in found]
        level = "substring" if rows else "none"
    return level, sorted(rows, key=lambda r: (r[0] not in RELEVANT, r[0] not in GENERAL))


def main():
    exact, normal = index()
    terms = dict(line.split("\t") for line in
                 (STAGING / "authoring/english_terms.tsv").read_text(encoding="utf-8").splitlines())
    drafted = {}
    path = BATCHES / "batch_english_bracketed.json"
    for file in sorted(BATCHES.glob("*english*.json")) if path.is_file() else []:
        for entry in read_json(file):
            drafted[entry["lemma"]] = [t.split(" (")[0] for s in entry["senses"]
                                       for t in [s["replace"][0][1], *s["alternatives"]]]
    results = []
    for lemma, english in terms.items():
        level, rows = look(english, exact, normal)
        good = [r for r in rows if r[0] in RELEVANT]
        usable = good or [r for r in rows if r[0] in GENERAL]

        def words(found):
            return {folded(w.strip()) for _, text in found for w in re.split(r"[,;/]", text)}

        known, known_good = words(rows), words(good)
        mine = drafted.get(lemma, [])
        results.append({"lemma": lemma, "english": english, "level": level,
                        "cstt_ocr": list(dict.fromkeys(f"[{s}] {t}" for s, t in rows))[:6]
                        if level in ("exact", "normalized") else [],
                        "subject_match": bool(good) and level in ("exact", "normalized"),
                        "general_only": level in ("exact", "normalized") and not good and bool(usable),
                        "wrong_subject_risk": level in ("exact", "normalized") and not usable,
                        "drafted": lemma in drafted,
                        "draft_matched": [w for w in mine if folded(w) in known],
                        "draft_matched_in_subject": [w for w in mine if folded(w) in known_good]})
    write_json(STAGING / "cstt_crosscheck.json", results)
    for label, rows in (("drafted", [r for r in results if r["drafted"]]),
                        ("queued", [r for r in results if not r["drafted"]])):
        counts = {k: sum(r["level"] == k for r in rows) for k in ("exact", "normalized", "substring", "none")}
        matched = sum(bool(r["draft_matched"]) for r in rows)
        print(label, len(rows), counts, "draft word matched", matched,
              "| relevant subject", sum(r["subject_match"] for r in rows),
              "general only", sum(r["general_only"] for r in rows),
              "wrong-subject only", sum(r["wrong_subject_risk"] for r in rows),
              "matched in subject", sum(bool(r["draft_matched_in_subject"]) for r in rows))


if __name__ == "__main__":
    main()
