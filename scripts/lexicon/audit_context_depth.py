#!/usr/bin/env python3
"""List entries that probably need more senses or a real counterexample."""
from common import BATCHES, STAGING, folded, read_json, write_json
from kaikki_index import build

LIGHT = "करना होना देना लेना रखना आना जाना पड़ना लगना मिलना उठाना बनाना".split()


def main():
    kaikki = build()
    found = []
    for path in sorted(BATCHES.glob("*.json")):
        for entry in read_json(path):
            if "english" in path.stem:
                continue
            key = folded(entry["lemma"])
            info = kaikki.get(key, {})
            verbs = [v for v in LIGHT if folded(f"{entry['lemma']} {v}") in kaikki]
            thin = len(entry["senses"]) == 1
            uncountered = all(s.get("counterexample_needed") for s in entry["senses"])
            reasons = []
            if info.get("live", 0) >= 2:
                reasons.append(f"{info['live']} current senses in Kaikki")
            if verbs:
                reasons.append("light verbs: " + " ".join(verbs))
            if reasons and (thin or uncountered):
                found.append({"batch": path.stem, "lemma": entry["lemma"], "senses": len(entry["senses"]),
                              "real_counterexample": not uncountered, "reasons": reasons,
                              "score": 3 * len(verbs) + info.get("live", 0) + 3 * info.get("topic", 0)})
    found.sort(key=lambda item: -item["score"])
    write_json(STAGING / "context_depth.json", found)
    print(len(found), "entries to deepen; top:", " ".join(item["lemma"] for item in found[:90]))


if __name__ == "__main__":
    main()
