#!/usr/bin/env python3
"""Mine further Persian, Arabic and Turkic loanwords from Kaikki into staging/queue_wave2.jsonl."""
import json
import re

from common import STAGING, ROOT, folded, read_json
from kaikki_index import build

LIGHT = "करना होना देना लेना रखना आना जाना पड़ना लगना मिलना उठाना बनाना".split()
PREFIXES = ["बे", "ना", "गैर", "बद", "ला", "हम", "खुश"]
SUFFIXES = ["दार", "बाज", "खोर", "मंद", "नाक", "गी", "इयत", "ियत"]
SKIP_POS = {"name", "character", "symbol", "suffix", "prefix", "phrase", "proverb", "particle", "num", "pron"}


def known():
    words = set()
    register = read_json(ROOT / "hindi_vetting/hindi_register.json")
    for section in ("urdu_to_hindi", "stiff_academic"):
        words |= {folded(k.strip("* ")) for k in register.get(section, {})}
    words |= {folded(w) for w in register.get("keep_as_is", [])}
    for path in (STAGING / "batches").glob("*.json"):
        for entry in read_json(path):
            words |= {folded(entry["lemma"]), *(folded(v) for v in entry.get("variants", []))}
            for sense in entry["senses"]:
                words |= {folded(source) for source, _ in sense["replace"]}
    for name in ("queue.jsonl", "skipped_low_value.jsonl"):
        for line in (STAGING / name).read_text(encoding="utf-8").splitlines():
            item = json.loads(line)
            words.add(folded(item.get("word") or item.get("lemma")))
    words |= {folded(w) for w in read_json(STAGING / "rejected.json", [])}
    return words


def main():
    kaikki = build()
    seen = known()
    rows = []
    for key, info in kaikki.items():
        word = info["word"]
        if (not info["origin"] or info.get("indic") or key in seen or not info["live"]
                or not re.fullmatch(r"[\u0900-\u097f-]{2,}", word) or set(info["pos"]) <= SKIP_POS):
            continue
        compounds = [v for v in LIGHT if folded(f"{word} {v}") in kaikki]
        affix = [a for a in PREFIXES if key.startswith(folded(a)) and len(key) > len(a) + 1]
        affix += [a for a in SUFFIXES if key.endswith(folded(a)) and len(key) > len(a) + 1]
        score = 4 * min(info["topic"], 3) + 3 * min(len(compounds), 3) + 2 * (info["live"] >= 2) + bool(affix) + 1
        rows.append({"word": word, "origin": info["origin"], "pos": info["pos"], "senses": info["live"],
                     "topic_senses": info["topic"], "light_verbs": compounds, "affix": affix, "score": score})
    rows.sort(key=lambda r: (-r["score"], -r["senses"], r["word"]))
    with open(STAGING / "queue_wave2.jsonl", "w", encoding="utf-8") as handle:
        for rank, row in enumerate(rows, 1):
            handle.write(json.dumps({"rank": rank, **row, "status": "draft"}, ensure_ascii=False) + "\n")
    print(len(rows), "words;", " ".join(f"{r['word']}" for r in rows[:220]))


if __name__ == "__main__":
    main()
