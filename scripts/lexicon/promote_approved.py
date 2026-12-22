#!/usr/bin/env python3
"""Dry run only: show what entries marked "approved" would add to the register. Never writes."""
import json

from common import BATCHES, ROOT, folded, read_json


CLEANUP = {"कमीज़": "replaces a Persian loanword with bare English; remove or replace before promoting"}


def main():
    register = read_json(ROOT / "hindi_vetting/hindi_register.json")
    flat = {folded(k.strip("* ")): v for k, v in register["urdu_to_hindi"].items()}
    keep = {folded(w) for w in register["keep_as_is"]}
    ruled = {folded(form): rule["id"] for rule in register.get("rules", [])
             for form in [rule.get("source", ""), *rule.get("forms", [])] if form}
    approved = [e for p in sorted(BATCHES.glob("*.json")) for e in read_json(p) if e["status"] == "approved"]
    conflicts = 0
    # Maintainer cleanup that must travel with any promotion.
    for source, reason in CLEANUP.items():
        if folded(source) in flat:
            print(f"  ! live register {source} -> {flat[folded(source)]}: {reason}")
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
