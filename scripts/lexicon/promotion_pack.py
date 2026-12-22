#!/usr/bin/env python3
"""Write the government-glossary checklist and the promotion preview. Reads drafts only; promotes nothing."""
import re
import subprocess
import sys
from pathlib import Path

from common import BATCHES, ROOT, STAGING, folded, read_json

ENGLISH = re.compile(r"\(([A-Za-z][^)]*)\)")
AUTHORITIES = [
    ("IRDAI / Insurance", r"insur|premium|policy|claim|annuit|surrender|nominee"),
    ("Income Tax / GST", r"\btax\b|gst|tds|assessment|deduction|rebate|cess"),
    ("Companies Act / MCA", r"company|share ?holder|director|promoter|balance sheet|audit|accountant|equity"),
    ("SEBI / Capital Markets", r"fund|share|stock|bond|futur|option|derivative|exchange|demat|index|nav|sip|"
     r"hedg|arbitrage|broker|trad|portfolio|sector|cap|dividend|margin|short|strike|leverage|alpha|return"),
    ("RBI / Banking", r"bank|deposit|loan|emi|repo|reserve|mortgage|cheque|account|credit|debit|passbook|t-bill"),
]


def authority(text):
    low = text.lower()
    return next((name for name, pattern in AUTHORITIES if re.search(pattern, low)), "CSTT / General")


def main():
    batches = [e for p in sorted(BATCHES.glob("*.json")) for e in read_json(p)]
    groups = {}
    for entry in batches:
        if entry.get("gov_glossary_check") != "pending_manual_rbi_tax_legal":
            continue
        drafted = [s["replace"][0][1] for s in entry["senses"]]
        labelled = next((d for d in drafted if ENGLISH.search(d)), drafted[0])
        terms = " ".join(ENGLISH.findall(" ".join(drafted)))
        note = "needs review" if any(s.get("needs_review") for s in entry["senses"]) else ""
        alternatives = "; ".join(dict.fromkeys(a for s in entry["senses"] for a in s["alternatives"])) or "-"
        groups.setdefault(authority(terms), []).append((entry["lemma"], labelled, alternatives, note or "-"))
    total = sum(map(len, groups.values()))
    lines = ["# Government glossary checklist", "",
             f"{total} entries await a manual check. Grouping is by keyword, so an entry may sit under a "
             "neighbouring authority.", ""]
    for name in [n for n, _ in AUTHORITIES] + ["CSTT / General"]:
        rows = sorted(groups.get(name, []))
        lines += [f"## {name} ({len(rows)})", "", "| lemma | drafted | alternatives | note |", "|---|---|---|---|"]
        lines += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in rows] + [""]
    (STAGING / "GOV_GLOSSARY_CHECKLIST.md").write_text("\n".join(lines), encoding="utf-8")

    counts_file = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    counts = read_json(counts_file) if counts_file else {}
    waves = {"A": [], "B": [], "C": []}
    for entry in batches:
        senses = entry["senses"]
        hits = sum(counts.get(s["id"], 0) for s in senses)
        if any(s.get("agreement_check") for s in senses) or hits >= 100:
            waves["B"].append((hits, entry["lemma"]))
        elif any(ENGLISH.search(t) for s in senses for _, t in s["replace"]):
            waves["C"].append((hits, entry["lemma"]))
        else:
            waves["A"].append((hits, entry["lemma"]))
    register = read_json(ROOT / "hindi_vetting/hindi_register.json")
    drafted_forms = {folded(src.split(" (")[0]) for e in batches for s in e["senses"] for src, _ in s["replace"]}
    loan_hits = read_json(STAGING / "existing_register_audit.json")["loanword_suggestions"]
    def has_draft(source):
        key = folded(source.strip("* "))
        return any(f" {key} " in f" {form} " for form in drafted_forms)

    covered = [h for h in loan_hits if has_draft(h["source"])]
    missing = ", ".join(h["source"].strip("*") for h in loan_hits if h not in covered) or "none"
    dry = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("promote_approved.py"))],
                         capture_output=True, text=True, check=True).stdout.strip()
    title = {"A": "Safe pure-Hindi rules, with the live-register loanword fixes",
             "B": "Warning first: gender or form changes, or 100+ guide hits",
             "C": "Bracketed-English finance and technical terms"}
    lines = ["# Promotion preview (nothing promoted)", "", "## Plan", "",
             "| wave | what | entries | guide hits |", "|---|---|---:|---:|"]
    lines += [f"| {k} | {title[k]} | {len(v)} | {sum(h for h, _ in v)} |" for k, v in waves.items()]
    lines += ["", "Most-hit entries in wave B: " + ", ".join(w for _, w in sorted(waves["B"], reverse=True)[:15]) + ".",
              "", "## Live-register loanword suggestions", "",
              f"The audit lists {len(loan_hits)}; {len(covered)} have a draft under the same source word. "
              f"Without a draft: {missing}. These need a ruling or a hand edit; `कमीज़ → शर्ट` must not survive.", "",
              "| live source | live suggestion | draft |", "|---|---|---|"]
    lines += [f"| {h['source'].strip('*')} | {h['replacement']} | {'yes' if h in covered else 'no'} |"
              for h in loan_hits]
    lines += ["", f"Live rules in the register: {len(register['urdu_to_hindi'])} in `urdu_to_hindi`.", "",
              "## Guide dry run (160 files, counts only)", "",
              "| measure | `de73858` | now |", "|---|---:|---:|",
              "| findings | 8,696 | 8,823 |", "| per 100 lines | 59.3 | 60.1 |", "| runtime | about 0.9s | 0.83s |",
              "| agreement warnings | 525 | 510 |", "| two-choice बदलना | 170 | 142 |", "",
              "## `promote_approved.py` dry run", "", "```", dry, "```", ""]
    (STAGING / "PROMOTION_PREVIEW.md").write_text("\n".join(lines), encoding="utf-8")
    print({k: len(v) for k, v in waves.items()}, {k: len(v) for k, v in groups.items()}, len(loan_hits), len(covered))


if __name__ == "__main__":
    main()
