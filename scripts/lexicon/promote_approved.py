#!/usr/bin/env python3
"""Dry run only: show what entries marked "approved" would add to the register. Never writes."""
import json

from common import BATCHES, ROOT, folded, read_json


# Live rules that any promotion must delete (maintainer ruling).
DELETIONS = {"कमीज़": "a Persian word must not become a bare English one; the draft offers ऊपरी वस्त्र (Shirt)"}


# Live rules keyed on an English term, which the draft engine cannot express: only the value changes.
UPDATES = {"Fixed Deposit": "सावधि निक्षेप (Fixed Deposit)", "Recurring Deposit": "आवर्ती निक्षेप (Recurring Deposit)"}


def apply_cleanup(register):
    """Return a copy of the register without the deleted urdu_to_hindi rules."""
    gone = {folded(w) for w in DELETIONS}
    new = {folded(k): v for k, v in UPDATES.items()}
    kept = {k: new.get(folded(k.strip("* ")), v) for k, v in register["urdu_to_hindi"].items()
            if folded(k.strip("* ")) not in gone}
    return {**register, "urdu_to_hindi": kept}


def main():
    register = read_json(ROOT / "hindi_vetting/hindi_register.json")
    flat = {folded(k.strip("* ")): v for k, v in register["urdu_to_hindi"].items()}
    keep = {folded(w) for w in register["keep_as_is"]}
    ruled = {folded(form): rule["id"] for rule in register.get("rules", [])
             for form in [rule.get("source", ""), *rule.get("forms", [])] if form}
    approved = [e for p in sorted(BATCHES.glob("*.json")) for e in read_json(p) if e["status"] == "approved"]
    conflicts = 0
    for source, reason in DELETIONS.items():
        if folded(source) in flat:
            print(f"- delete urdu_to_hindi {source} -> {flat[folded(source)]}: {reason}")
    for source, value in UPDATES.items():
        if folded(source) in flat:
            print(f"~ update urdu_to_hindi {source}: {flat[folded(source)]} -> {value}")
    for entry in approved:
        for sense in entry["senses"]:
            forms = [source for source, _ in sense["replace"]]
            conditional = any(k != "allow_gap_tokens" for k in sense["when"])
            rule = {"id": sense["id"], "tier": 1, "action": "replace", "match_type": "word", "source": forms[0],
                    "forms": forms[1:], "status": "draft", "severity": "warn",
                    "preferred": sense["replace"][0][1], "alternatives": sense["alternatives"]}
            print("+ " + json.dumps(rule, ensure_ascii=False))
            if conditional:
                print(f"  ! {sense['id']}: has context conditions that the current engine cannot express")
                conflicts += 1
            for source, target in sense["replace"]:
                key = folded(source)
                for found, message in ((key in flat and folded(flat[key]) != folded(target),
                                        f"urdu_to_hindi already suggests {flat.get(key)}"),
                                       (key in keep, "keep_as_is currently protects it"),
                                       (key in ruled, f"rule {ruled.get(key)} already matches it")):
                    if found:
                        print(f"  ! {source}: {message}")
                        conflicts += 1
    print(f"{len(approved)} approved entrie(s), {conflicts} conflict(s). Dry run: nothing was written.")


if __name__ == "__main__":
    main()
