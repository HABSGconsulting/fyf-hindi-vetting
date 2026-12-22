#!/usr/bin/env python3
"""Compile the compact authoring files in staging/authoring/ into draft batch JSON.

Line: lemma|origin|pos|source>target;...|alternatives;...|flags|conditions|example|counterexample
`@a,b` sets the domain. Lines with the same lemma become senses of one entry.
Flags: A = check agreement, R = needs human review, N = do not generate inflections.
Conditions: next=a,b prev= !next= !prev=. The counterexample must be a different sense, idiom or neighbouring
phrase. Leave it empty when there is none: the sense is then marked counterexample_needed.
Source spelling variants are separated with `~` in the lemma field.
"""
from common import BATCHES, DATA, GAP_TOKENS, STAGING, folded, origin_indexes, write_json
from inflect import expand, unattested

KEYS = {"next": "next_any", "prev": "prev_any", "!next": "not_next_any", "!prev": "not_prev_any"}
TODAY = "2026-12-22"
# English banking, tax and law terms that the CSTT dump cannot check.
MANUAL_CHECK = set((DATA / "rbi_tax_legal_terms.txt").read_text(encoding="utf-8").split(";"))
UNCONFIRMED = {folded(w) for w in "तिजोरी दिवालिया मलबा घटिया बहीखाता बही-खाता बारात रूपी".split()}


def compile_file(path):
    entries, domain = {}, ["everyday"]
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        if line.startswith("@"):
            domain = line[1:].split(",")
            continue
        fields = line.split("|")
        if len(fields) != 9:
            raise SystemExit(f"{path.name}:{number}: expected 9 fields, got {len(fields)}")
        lemma, origin, pos, pairs, alts, flags, conditions, example, counter = fields
        pairs = [pair.split(">") for pair in pairs.split(";")]
        when = {"allow_gap_tokens": GAP_TOKENS}
        for condition in conditions.split():
            key, words = condition.split("=")
            when[KEYS[key]] = words.split(",")
        lemma, *variants = lemma.split("~")
        reason, changes = None, False
        if "N" not in flags:
            pairs, changes, reason = expand(pos, pairs)
        entry = entries.setdefault(folded(lemma), {
            "lemma": lemma, "origin": origin, "homograph": False, "domain": domain, "status": "draft",
            "senses": [], "variants": variants,
            "provenance": {"source": "drafted under EDITORIAL_POLICY.md, not yet human-reviewed",
                           "license": "MIT; internally written text", "etymology_verified": False,
                           "date": TODAY}})
        sense = {"id": f"{lemma}.{len(entry['senses']) + 1}", "when": when, "pos": pos, "replace": pairs,
                 "alternatives": [a for a in alts.split(";") if a], "agreement_check": "A" in flags or changes,
                 "examples": [example], "counterexamples": [counter] if counter else []}
        if not counter:
            sense["counterexample_needed"] = True
        if reason:
            sense["inflection_gap"] = reason
        missing = unattested(pos, pairs) if "N" not in flags else []
        if missing:
            sense["unattested_forms"] = missing
            sense["needs_review"] = True
        if "R" in flags:
            sense["needs_review"] = True
        entry["senses"].append(sense)
        entry["homograph"] = len(entry["senses"]) > 1
    loan, indic = origin_indexes()
    for key, entry in entries.items():
        confirmed = (indic.get(key) or loan.get(key) or (None, ""))[1] == "kaikki"
        entry["provenance"]["etymology_verified"] = confirmed and key not in UNCONFIRMED
        if key in UNCONFIRMED and not confirmed:
            for sense in entry["senses"]:
                sense["needs_review"] = True
    if "english" in path.stem:
        for entry in entries.values():
            if entry["lemma"] in MANUAL_CHECK:
                entry["gov_glossary_check"] = "pending_manual_rbi_tax_legal"
    return list(entries.values())


if __name__ == "__main__":
    BATCHES.mkdir(parents=True, exist_ok=True)
    for source in sorted((STAGING / "authoring").glob("*.txt")):
        write_json(BATCHES / (source.stem + ".json"), compile_file(source))
        print(source.stem)
