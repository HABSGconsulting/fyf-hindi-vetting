#!/usr/bin/env python3
"""Count how often drafted and queued words occur in a consumer repo's Hindi Markdown.

Usage: scan_corpus.py /path/to/repo. Only counts are written: no text and no file names, because this
repository is public and the corpus may be private.
"""
import collections
import json
import re
import sys
from pathlib import Path

from common import CACHE, BATCHES, STAGING, folded, read_json, tokens, write_json
from inflect import KAIKKI, adjective, decline, gender_of


def phrases(files):
    counts, documents = collections.Counter(), collections.Counter()
    for path in files:
        text = path.read_text(encoding="utf-8", errors="replace")
        text = re.sub(r"```.*?```|\]\([^)]*\)|https?://\S+", " ", text, flags=re.S)
        words = tokens(text)
        here = collections.Counter(" ".join(words[i:i + n]) for n in (1, 2, 3) for i in range(len(words) - n + 1))
        counts.update(here)
        documents.update(here.keys())
    return counts, documents


def forms_of(word):
    found = {word, *decline(word, gender_of(word) or "m"), *(adjective(word) or [])}
    info = KAIKKI.get(folded(word), {})
    if "noun" in info.get("pos", []) or "adj" in info.get("pos", []):
        found |= set(info.get("forms", []))
    return found


def main(root):
    files = sorted(Path(root).rglob("*.hi.md"))
    counts, documents = phrases(files)

    def measure(forms):
        keys = {" ".join(tokens(f)) for f in forms} - {""}
        return sum(counts[k] for k in keys), max((documents[k] for k in keys), default=0)

    drafted, wave2 = {}, {}
    for path in sorted(BATCHES.glob("*.json")):
        for entry in read_json(path):
            forms = {source.split(" (")[0] for sense in entry["senses"] for source, _ in sense["replace"]}
            hits, docs = measure(forms)
            if hits:
                drafted[entry["lemma"]] = {"hits": hits, "files": docs, "batch": path.stem}
    for line in (STAGING / "queue_wave2.jsonl").read_text(encoding="utf-8").splitlines():
        word = json.loads(line)["word"]
        hits, docs = measure(forms_of(word))
        if hits:
            wave2[word] = {"hits": hits, "files": docs}
    skipped = {}
    for line in (STAGING / "skipped_low_value.jsonl").read_text(encoding="utf-8").splitlines():
        word = json.loads(line)["lemma"].strip("*")
        hits, docs = measure(forms_of(word))
        if hits:
            skipped[word] = {"hits": hits, "files": docs}

    def ordered(data):
        return dict(sorted(data.items(), key=lambda item: (-item[1]["hits"], item[0])))

    write_json(CACHE / "corpus_priority.json", {"hindi_files": len(files), "drafted": ordered(drafted),
                                                  "queue_wave2": ordered(wave2), "skipped": ordered(skipped)})
    for label, data in (("drafted", drafted), ("wave2", wave2), ("skipped", skipped)):
        print(label, len(data), " ".join(f"{w}:{v['hits']}" for w, v in list(ordered(data).items())[:110]))


if __name__ == "__main__":
    main(sys.argv[1])
