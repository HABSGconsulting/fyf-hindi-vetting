#!/usr/bin/env python3
"""Find suggestions that are loanwords, also trying क/ग and ज/ज़ spellings. Read-only for the register."""
from common import BATCHES, ROOT, STAGING, folded, loan_hit, origin_indexes, read_json, tokens, write_json


def variants(token):
    yield token, "as written"
    for a, b in (("क", "ग"), ("ग", "क")):
        for i, ch in enumerate(token):
            if ch == a:
                yield token[:i] + b + token[i + 1:], f"{a}→{b}"


def main():
    loan, indic = origin_indexes()
    rows = []

    def check(where, key, text):
        for token in tokens(text):
            if token in indic:
                continue
            for form, how in variants(token):
                # A swapped spelling must be a listed word itself; stripping endings from it too
                # turns real words into false hits (रोकना -> रोगना -> रोगन).
                hit = loan_hit(form, loan, indic) if how == "as written" else (form if form in loan and form not in indic else None)
                if hit:
                    rows.append({"where": where, "source": key, "suggestion": text, "token": token,
                                 "matches": hit, "how": how})
                    break

    register = read_json(ROOT / "hindi_vetting/hindi_register.json")
    for section in ("urdu_to_hindi", "stiff_academic"):
        for key, value in register[section].items():
            check(section, key, value)
    for rule in register.get("rules", []):
        for text in [rule.get("preferred", ""), *rule.get("alternatives", [])]:
            check("rules", rule["id"], text)
    for path in sorted(BATCHES.glob("*.json")):
        for entry in read_json(path):
            for sense in entry["senses"]:
                for text in [t for _, t in sense["replace"][:1]] + sense["alternatives"]:
                    check(path.stem, sense["id"], text)
    write_json(STAGING / "loanword_scan.json", rows)
    for r in rows:
        print(r["where"], r["source"], "->", r["suggestion"], "|", r["token"], "~", r["matches"], r["how"])
    print(len(rows), "hits")


if __name__ == "__main__":
    main()
