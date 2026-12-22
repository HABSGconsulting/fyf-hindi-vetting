#!/usr/bin/env python3
"""Compile the compact authoring files in staging/authoring/ into draft batch JSON.

Line: lemma|origin|pos|source>target;...|alternatives;...|flags|conditions|example|counterexample
`@a,b` sets the domain. Lines with the same lemma become senses of one entry.
Flags: A = check agreement, R = needs human review. Conditions: next=a,b prev= !next= !prev=
An empty counterexample is the example with the replacement applied.
"""
from common import BATCHES, GAP_TOKENS, STAGING, folded, write_json

KEYS = {"next": "next_any", "prev": "prev_any", "!next": "not_next_any", "!prev": "not_prev_any"}
TODAY = "2026-12-22"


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
        if not counter:
            counter = example
            for source, target in sorted(pairs, key=lambda p: -len(p[0])):
                if source in counter:
                    counter = counter.replace(source, target)
                    break
        entry = entries.setdefault(folded(lemma), {
            "lemma": lemma, "origin": origin, "homograph": False, "domain": domain, "status": "draft",
            "senses": [],
            "provenance": {"source": "drafted under EDITORIAL_POLICY.md, not yet human-reviewed",
                           "license": "MIT; internally written text", "etymology_verified": False,
                           "date": TODAY}})
        sense = {"id": f"{lemma}.{len(entry['senses']) + 1}", "when": when, "pos": pos, "replace": pairs,
                 "alternatives": [a for a in alts.split(";") if a], "agreement_check": "A" in flags,
                 "examples": [example], "counterexamples": [counter]}
        if "R" in flags:
            sense["needs_review"] = True
        entry["senses"].append(sense)
        entry["homograph"] = len(entry["senses"]) > 1
    return list(entries.values())


if __name__ == "__main__":
    BATCHES.mkdir(parents=True, exist_ok=True)
    for source in sorted((STAGING / "authoring").glob("*.txt")):
        write_json(BATCHES / (source.stem + ".json"), compile_file(source))
        print(source.stem)
