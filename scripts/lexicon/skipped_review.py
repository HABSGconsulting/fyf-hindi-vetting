#!/usr/bin/env python3
"""Write staging/SKIPPED_REVIEW.md: skipped words grouped by what they need from the maintainer."""
import json

from common import CACHE, STAGING, folded, read_json

RARE = ("इश्क मुहब्बत नूर बोरियत खुशबू तिलिस्म दफन बमुश्किल माحول कत्लेआम चौहद्दी जिल्द बाजीगरी आमादा कुर्बान नामी फतह "
        "बेकरार बेतहाशा सुराख होशोहवास जज़्बा शुबहा सवालात नुक़्ता बेगम तोप बारूद कुली").split()


def main():
    proposals = {}
    for line in (STAGING / "skipped_proposals.tsv").read_text(encoding="utf-8").splitlines():
        if not line.startswith("#"):
            word, options, note = line.split("\t")
            proposals[folded(word)] = (word, options, note)
    hits = {folded(w): v["hits"] for w, v in read_json(CACHE / "corpus_priority.json", {}).get("skipped", {}).items()}
    hits.update({folded(w): v["hits"] for w, v in read_json(CACHE / "corpus_priority.json", {}).get("queue_wave2", {}).items()
                 if folded(w) in proposals})
    skipped = [json.loads(l) for l in (STAGING / "skipped_low_value.jsonl").read_text(encoding="utf-8").splitlines()]
    everyday, rare, handled, unsorted = {}, [], [], []
    for item in skipped:
        word, key = item["lemma"], folded(item["lemma"])
        if key in proposals:
            everyday[key] = proposals[key]
        elif word in RARE:
            rare.append(word)
        elif item["reason"].startswith(("Indic", "spelling", "bare")):
            handled.append(word)
        else:
            unsorted.append(word)
    for key, row in proposals.items():
        everyday.setdefault(key, row)
    rows = sorted(everyday.items(), key=lambda kv: -hits.get(kv[0], 0))
    text = ["# Skipped words", "", f"## Everyday words that need your decision ({len(rows)})", "",
            "Proposals are unreviewed. Hits are counts in the Hindi guides.", "",
            "| Word | Hits | Proposal | Note |", "|---|---:|---|---|"]
    text += [f"| {word} | {hits.get(key, 0)} | {options} | {note} |" for key, (word, options, note) in rows]
    text += ["", f"## No proposal yet, mostly app or English words ({len(unsorted)})", "",
             "| Word | Hits |", "|---|---:|"]
    text += [f"| {w} | {hits.get(folded(w), 0)} |" for w in sorted(unsorted, key=lambda w: -hits.get(folded(w), 0))]
    text += ["", f"## Rare, poetic or archaic: safely skipped ({len(rare)})", "", "| Words |", "|---|",
             "| " + ", ".join(rare) + " |", "",
             f"## Already covered elsewhere, or Indic ({len(handled)})", "", ", ".join(handled), ""]
    (STAGING / "SKIPPED_REVIEW.md").write_text("\n".join(text), encoding="utf-8")
    print("everyday", len(rows), "unsorted", len(unsorted), "rare", len(rare), "handled", len(handled))


if __name__ == "__main__":
    main()
