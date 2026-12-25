#!/usr/bin/env python3
"""Write staging/REVIEW_DASHBOARD.md from the current batches and reports."""
import json

from common import BATCHES, STAGING, loan_hit, origin_indexes, read_json, tokens


def table(head, rows):
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(str(c).replace("|", "/") for c in row) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def main():
    loan, indic = origin_indexes()
    entries = [(p.stem, e) for p in sorted(BATCHES.glob("*.json")) for e in read_json(p)]
    review, unverified, agreement, odd, leaks = [], [], [], [], []
    for batch, entry in entries:
        if not entry["provenance"].get("etymology_verified"):
            unverified.append(entry["lemma"])
        for sense in entry["senses"]:
            source, target = sense["replace"][0]
            if sense.get("needs_review"):
                review.append((batch, source, target, "unattested forms" if sense.get("unattested_forms") else "marked"))
            if sense["agreement_check"]:
                agreement.append((batch, entry["lemma"], sense["id"], f"{source} → {target}"))
            if sense.get("unattested_forms"):
                odd.append((batch, sense["id"], ", ".join(sense["unattested_forms"])))
            allowed = set(sense.get("borrowed_exception", {}).get("tokens", []))
            for text in [t for _, t in sense["replace"]] + sense["alternatives"]:
                leaks += [(batch, sense["id"], w) for w in tokens(text) if loan_hit(w, loan, indic) and w not in allowed]
    cstt = [r for r in read_json(STAGING / "cstt_crosscheck.json", []) if r["drafted"]]
    subject = [(r["lemma"], r["english"], "; ".join(r["cstt_ocr"][:3])) for r in cstt if r["subject_match"]]
    none = [r["lemma"] for r in cstt if r["level"] in ("none", "substring")]
    other = [r["lemma"] for r in cstt if r.get("wrong_subject_risk")]
    senses = [s for _, e in entries for s in e["senses"]]
    pending = [e["lemma"] for _, e in entries if e.get("gov_glossary_check")]
    waiting = [r["lemma"] for r in map(json.loads, (STAGING / "skipped_low_value.jsonl").read_text(encoding="utf-8").splitlines())
               if r["reason"] == "awaiting_user_ruling"]
    text = f"""# Review dashboard

Every entry is an unreviewed draft. Passing the validator does not show that a suggestion reads well.

- Entries: {len(entries)}, senses: {len(senses)} ({len(senses) / len(entries):.2f} per entry)
- Senses with a different-sense counterexample: {sum(bool(s["counterexamples"]) for s in senses)}
- Senses marked `counterexample_needed`: {sum(bool(s.get("counterexample_needed")) for s in senses)}
- Loanwords found in any replacement or alternative: **{len(leaks)}**
  (checked against the pipeline's own loanword lists, which are incomplete)

## Awaiting your ruling ({len(waiting)} words)
{", ".join(waiting)}

## Government glossary check still pending ({len(pending)} English entries)
These are banking, tax or law terms. padkosh has no such subjects, so check them against RBI, tax and legal
glossaries. A missing CSTT match here is not a failed check.

{", ".join(pending)}

## CSTT hits from a relevant subject: {len(subject)} drafted terms (listed in section 5)

## 1. Needs review ({len(review)} senses)
{table(["Batch", "Source", "Suggestion", "Why"], review)}
## 2. Etymology not confirmed by Kaikki ({len(unverified)} entries)
{", ".join(unverified)}

## 3. Senses that need an agreement check ({len(agreement)} senses)
{table(["Batch", "Lemma", "Sense", "Change"], agreement)}
## 4. Generated forms missing from Kaikki's tables ({len(odd)})
{table(["Batch", "Sense", "Forms"], odd)}
## 5. English terms and CSTT (OCR text: check spelling)
### With a commerce, economics, accountancy, administration or political-science hit ({len(subject)})
{table(["Term", "English", "CSTT leads"], subject)}
### Only from unrelated subjects ({len(other)}): do not rely on the CSTT word
{", ".join(other)}

### No CSTT headword ({len(none)})
{", ".join(none)}

## 6. Loanwords in replacements ({len(leaks)})
{table(["Batch", "Sense", "Word"], leaks) if leaks else "None found."}
"""
    (STAGING / "REVIEW_DASHBOARD.md").write_text(text, encoding="utf-8")
    print("entries", len(entries), "senses", len(senses), "countered", sum(bool(s["counterexamples"]) for s in senses),
          "needed", sum(bool(s.get("counterexample_needed")) for s in senses), "review_entries",
          sum(any(s.get("needs_review") for s in e["senses"]) for _, e in entries), "leaks", len(leaks))


if __name__ == "__main__":
    main()
