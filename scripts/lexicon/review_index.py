#!/usr/bin/env python3
"""Write staging/REVIEW_INDEX.md: everything marked needs_review first, then ambiguous words."""
from common import BATCHES, STAGING, read_json


def main():
    review, contextual = [], []
    for path in sorted(BATCHES.glob("*.json")):
        for entry in read_json(path):
            for sense in entry["senses"]:
                source, target = sense["replace"][0]
                row = f"| {path.stem} | {source} | {target} | {'; '.join(sense['alternatives'])} |"
                if sense.get("needs_review"):
                    review.append(row)
                elif entry["homograph"] or len(sense["when"]) > 1:
                    contextual.append(row)
    head = "| Batch | Source | Suggestion | Alternatives |\n|---|---|---|---|\n"
    text = "# Review index\n\nEvery entry is an unreviewed draft. Start at the top.\n"
    for title, rows in (("Needs review", review), ("Context-dependent senses", contextual)):
        text += f"\n## {title} ({len(rows)})\n\n{head}" + "\n".join(rows) + "\n"
    (STAGING / "REVIEW_INDEX.md").write_text(text, encoding="utf-8")
    print("needs_review", len(review), "contextual", len(contextual))


if __name__ == "__main__":
    main()
