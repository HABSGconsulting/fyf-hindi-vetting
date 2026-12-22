#!/usr/bin/env python3
"""Flag which English-batch suggestions also occur in the OCR-derived CSTT terms (padkosh).

Only a yes/no per suggestion is written out; no glossary text is copied. A match is a lead for a
reviewer, not proof: the source is OCR, and the subject of the matched term is not compared.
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


def main():
    database = load(CACHE / "padkosh_seed.sql")
    columns = [row[1] for row in database.execute("PRAGMA table_info(translations)")]
    term_column = next(c for c in columns if "term" in c)
    text_column = next(c for c in columns if c in ("text", "hi", "value", "word"))
    database.execute(f"CREATE INDEX i ON translations({term_column})")
    database.execute("CREATE INDEX j ON terms(en_norm)")
    results = []
    for entry in read_json(BATCHES / "batch_english_bracketed.json"):
        for sense in entry["senses"]:
            target = sense["replace"][0][1]
            hindi, english = re.match(r"(.*) \((.*)\)$", target).groups()
            rows = database.execute(
                f"SELECT t.{text_column} FROM terms e JOIN translations t ON t.{term_column}=e.id "
                "WHERE e.en_norm=?", (english.lower(),)).fetchall()
            known = {folded(r[0]) for r in rows}
            wanted = [hindi, *sense["alternatives"]]
            results.append({"lemma": entry["lemma"], "english": english, "term_found": bool(rows),
                            "matched": [w for w in wanted if folded(w) in known]})
    write_json(STAGING / "cstt_crosscheck.json", results)
    print("checked", len(results), "term found", sum(r["term_found"] for r in results),
          "suggestion matched", sum(bool(r["matched"]) for r in results))


if __name__ == "__main__":
    main()
