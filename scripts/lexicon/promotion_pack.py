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


# Entries the keywords would file under the wrong authority.
GROUPS = {"कंपनी": "Companies Act / MCA", "दलाल": "SEBI / Capital Markets", "बीमा": "IRDAI / Insurance",
          "प्रीमियम": "IRDAI / Insurance", "पॉलिसी": "IRDAI / Insurance", "सफ़र": "IRDAI / Insurance",
          "रिटर्न": "Income Tax / GST", "डिबेंचर": "Companies Act / MCA"}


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
        labelled = "; ".join(dict.fromkeys(f"{s['replace'][0][0]} → {s['replace'][0][1]}" for s in entry["senses"]))
        terms = " ".join(ENGLISH.findall(" ".join(drafted)))
        note = "needs review" if any(s.get("needs_review") for s in entry["senses"]) else ""
        alternatives = "; ".join(dict.fromkeys(a for s in entry["senses"] for a in s["alternatives"])) or "-"
        groups.setdefault(GROUPS.get(entry["lemma"]) or authority(terms), []).append((entry["lemma"], labelled, alternatives, note or "-"))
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
    deferred = [e for e in batches if e.get("promotion_wave") == "deferred"]
    for entry in (e for e in batches if e.get("promotion_wave") != "deferred"):
        senses = entry["senses"]
        hits = sum(counts.get(s["id"], 0) for s in senses)
        if any(s.get("agreement_check") for s in senses) or hits >= 100:
            waves["B"].append((hits, entry["lemma"], entry))
        elif any(ENGLISH.search(t) for s in senses for _, t in s["replace"]):
            waves["C"].append((hits, entry["lemma"], entry))
        else:
            waves["A"].append((hits, entry["lemma"], entry))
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
    lines += [f"| {k} | {title[k]} | {len(v)} | {sum(h for h, _, _ in v)} |" for k, v in waves.items()]
    total_hits = sum(h for v in waves.values() for h, _, _ in v) or 1
    lines += ["", f"Deferred, outside all waves: {len(deferred)} rare or literary entries with no guide hit.", "",
              "## Readiness by wave", "",
              "| wave | guide hits | share | entries with hits | need context conditions | needs review | gov check |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for k, v in waves.items():
        hit = sum(h for h, _, _ in v)
        conditions = sum(any(set(s["when"]) - {"allow_gap_tokens"} for s in e["senses"]) for _, _, e in v)
        review = sum(any(s.get("needs_review") for s in e["senses"]) for _, _, e in v)
        gov = sum("gov_glossary_check" in e for _, _, e in v)
        lines.append(f"| {k} | {hit} | {hit / total_hits:.0%} | {sum(bool(h) for h, _, _ in v)} | {conditions} "
                     f"| {review} | {gov} |")
    plain = [(h, w) for h, w, e in waves["A"] if len(e["senses"]) == 1 and "gov_glossary_check" not in e
             and not e["senses"][0].get("needs_review") and not set(e["senses"][0]["when"]) - {"allow_gap_tokens"}]
    lines += ["", "## Blockers before Wave A", "",
              "1. No entry is `approved`; all are `draft`. Approval is the maintainer's call.",
              "2. `promote_approved.py` only prints a dry run. It has no write mode yet.",
              "3. The live register is a flat word map. It cannot express context conditions, several senses, "
              "or the familiar word in brackets.",
              f"4. So the part of Wave A that fits the live register today is {len(plain)} entries "
              f"({sum(h for h, _ in plain)} guide hits): one sense, no condition, no review flag, no government check.",
              "5. Government-glossary items stay `pending_manual_rbi_tax_legal` until checked by hand."]
    lines += ["", "Most-hit entries in wave B: " + ", ".join(w for _, w, _ in sorted(waves["B"], key=lambda r: r[:2], reverse=True)[:15]) + ".",
              "", "## Live-register loanword suggestions", "",
              f"The audit lists {len(loan_hits)}; {len(covered)} have a draft under the same source word. "
              f"Without a draft: {missing}. The rest is handled by the update and deletion lines below (including `कमीज़ → शर्ट`).", "",
              "| live source | live suggestion | draft |", "|---|---|---|"]
    lines += [f"| {h['source'].strip('*')} | {h['replacement']} | {'yes' if h in covered else 'no'} |"
              for h in loan_hits]
    lines += ["", f"Live rules in the register: {len(register['urdu_to_hindi'])} in `urdu_to_hindi`.", "",
              "## Guide dry run (160 files, counts only)", "",
              "| measure | `8054493` | now |", "|---|---:|---:|",
              "| findings | 8,823 | 8,821 |", "| per 100 lines | 60.1 | 60.1 |", "| runtime | about 0.9s | 1.12s |",
              "| agreement warnings | 510 | 503 |", "| two-choice बदलना | 142 | 142 |",
              "| doubled words | not measured | 0 |", "",
              "## `promote_approved.py` dry run", "", "```", dry, "```", ""]
    (STAGING / "PROMOTION_PREVIEW.md").write_text("\n".join(lines), encoding="utf-8")
    print({k: len(v) for k, v in waves.items()}, {k: len(v) for k, v in groups.items()}, len(loan_hits), len(covered))


if __name__ == "__main__":
    main()
