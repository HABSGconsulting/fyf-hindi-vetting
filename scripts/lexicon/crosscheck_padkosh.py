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
    for table in ("terms", "translations"):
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


def index():
    database = load(CACHE / "padkosh_seed.sql")
    columns = [row[1] for row in database.execute("PRAGMA table_info(translations)")]
    term_column = next(c for c in columns if "term" in c)
    text_column = next(c for c in columns if c in ("text", "hi", "value", "word"))
    hindi = {}
    for term_id, text in database.execute(f"SELECT {term_column}, {text_column} FROM translations"):
        hindi.setdefault(term_id, []).append(text)
    exact, normal = {}, {}
    for term_id, english in database.execute("SELECT id, en FROM terms"):
        exact.setdefault(english, []).extend(hindi.get(term_id, []))
        normal.setdefault(normalize(english), []).extend(hindi.get(term_id, []))
    return exact, normal


def look(english, exact, normal):
    key = normalize(english)
    if english in exact:
        return "exact", exact[english]
    if key in normal:
        return "normalized", normal[key]
    inside = [h for other, words in normal.items() if f" {key} " in f" {other} " for h in words]
    return ("substring", inside) if inside else ("none", [])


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
        level, words = look(english, exact, normal)
        unique = list(dict.fromkeys(words))
        known = {folded(w.strip()) for text in unique for w in re.split(r"[,;/]", text)}
        results.append({"lemma": lemma, "english": english, "level": level,
                        "cstt_ocr": unique[:6] if level in ("exact", "normalized") else [],
                        "drafted": lemma in drafted,
                        "draft_matched": [w for w in drafted.get(lemma, []) if folded(w) in known]})
    write_json(STAGING / "cstt_crosscheck.json", results)
    for label, rows in (("drafted", [r for r in results if r["drafted"]]),
                        ("queued", [r for r in results if not r["drafted"]])):
        counts = {k: sum(r["level"] == k for r in rows) for k in ("exact", "normalized", "substring", "none")}
        matched = sum(bool(r["draft_matched"]) for r in rows)
        print(label, len(rows), counts, "draft word matched", matched)


if __name__ == "__main__":
    main()
