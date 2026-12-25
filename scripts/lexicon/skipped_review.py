#!/usr/bin/env python3
"""Write staging/SKIPPED_REVIEW.md: skipped words grouped by what they need from the maintainer.

Alphabetical on purpose: hit counts, and an order based on them, come from private repositories.
"""
import json

from common import STAGING, folded

RARE = ("इश्क मुहब्बत नूर बोरियत खुशबू तिलिस्म दफन बमुश्किल माحول कत्लेआम चौहद्दी जिल्द बाजीगरी आमादा कुर्बान नामी फतह "
        "बेकरार बेतहाशा सुराख होशोहवास जज़्बा शुबहा सवालात नुक़्ता बेगम तोप बारूद कुली").split()


def main():
    proposals = {}
    for line in (STAGING / "skipped_proposals.tsv").read_text(encoding="utf-8").splitlines():
        if not line.startswith("#"):
            word, options, note = line.split("\t")
            proposals[folded(word)] = (word, options, note)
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
    rows = sorted(everyday.items())
    text = ["# Skipped words", "", f"## Everyday words that need your decision ({len(rows)})", "",
            "Proposals are unreviewed.", "",
            "| Word | Proposal | Note |", "|---|---|---|"]
    text += [f"| {word} | {options} | {note} |" for _key, (word, options, note) in rows]
    text += ["", f"## No proposal yet, mostly app or English words ({len(unsorted)})", "",
             "| Word |", "|---|"]
    text += [f"| {w} |" for w in sorted(unsorted)]
    text += ["", f"## Rare, poetic or archaic: safely skipped ({len(rare)})", "", "| Words |", "|---|",
             "| " + ", ".join(rare) + " |", "",
             f"## Already covered elsewhere, or Indic ({len(handled)})", "", ", ".join(handled), ""]
    (STAGING / "SKIPPED_REVIEW.md").write_text("\n".join(text), encoding="utf-8")
    print("everyday", len(rows), "unsorted", len(unsorted), "rare", len(rare), "handled", len(handled))


if __name__ == "__main__":
    main()
