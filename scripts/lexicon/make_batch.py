#!/usr/bin/env python3
"""Compile the compact authoring files in staging/authoring/ into draft batch JSON.

Line: lemma|origin|pos|source>target;...|alternatives;...|flags|conditions|example|counterexample
`@a,b` sets the domain. Lines with the same lemma become senses of one entry.
Flags: A = check agreement, R = needs human review, N = do not generate inflections.
Conditions: next=a,b prev= !next= !prev=. The counterexample must be a different sense, idiom or neighbouring
phrase. Leave it empty when there is none: the sense is then marked counterexample_needed.
Source spelling variants are separated with `~` in the lemma field.
"""
import re
from common import BATCHES, DATA, GAP_TOKENS, STAGING, folded, origin_indexes, tokens, write_json, word_list
from inflect import adjective, expand, gender_of, unattested
from validate_batch import covered, sense_matches

KEYS = {"next": "next_any", "prev": "prev_any", "!next": "not_next_any", "!prev": "not_prev_any",
        "earlier": "earlier_any", "!earlier": "not_earlier_any"}
TODAY = "2026-12-22"
# English banking, tax and law terms that the CSTT dump cannot check.
MANUAL_CHECK = set((DATA / "rbi_tax_legal_terms.txt").read_text(encoding="utf-8").split(";"))
UNCONFIRMED = {folded(w) for w in "तिजोरी दिवालिया मलबा घटिया बहीखाता बही-खाता बारात रूपी".split()}


DEFERRED = {folded(w) for w in (DATA / "deferred.txt").read_text(encoding="utf-8").split()}


def agreement(pos, pair, flagged, changes):
    """True when the words around the suggestion may need a new gender, number or form."""
    source, target = (p.split(" (")[0].split() for p in pair)
    if pos == "noun" and source and target:
        if target[-1].endswith("ना") and not source[-1].endswith("ना"):
            return True  # noun replaced by a verb
        a, b = gender_of(source[-1]), gender_of(target[-1])
        return a != b if a and b else flagged or changes
    if pos == "verb" and len(source) > 1 and len(target) > 1:
        a, b = gender_of(source[-2]), gender_of(target[-2])
        return a != b if a and b else flagged
    if pos == "adjective" and source and target:
        return bool(adjective(source[-1])) != bool(adjective(target[-1])) or flagged
    return flagged or changes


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
            when[KEYS[key]] = words.replace("_", " ").split(",")
        for source, _ in pairs:
            if not tokens(source):  # the engine matches Hindi words only
                raise SystemExit(f"{path.name}:{number}: source {source!r} has no Hindi word")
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
                 "alternatives": [a for a in alts.split(";") if a],
                 "agreement_check": agreement(pos, pairs[0], "A" in flags, changes),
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
        if (key in indic and key in loan) or key in word_list("homographs.txt"):
            entry["indic_homograph"] = True
        entry["provenance"]["etymology_verified"] = confirmed and key not in UNCONFIRMED
        if key in UNCONFIRMED and not confirmed:
            for sense in entry["senses"]:
                sense["needs_review"] = True
    for entry in entries.values():
        if re.search(r"wave2_0(0[89]|1\d|2[0-2])$", path.stem) and folded(entry["lemma"]) in DEFERRED:
            entry["promotion_wave"] = "deferred"  # rare or literary, and no hit in the guides
    for entry in entries.values():
            # Every suggestion built on the बीमा placeholder waits for the same IRDAI check.
            insurance = any("सुरक्षा-अ" in target for sense in entry["senses"] for _, target in sense["replace"])
            if insurance or entry["lemma"] in ("बीमा", "अल्फ़ा", "कंपनी", "म्यूचुअल फंड", "स्टेशन", "टी-बिल", "बुक", "इक्विटी", "Fixed Deposit", "Recurring Deposit") or ("english" in path.stem and entry["lemma"] in MANUAL_CHECK):
                entry["gov_glossary_check"] = "pending_manual_rbi_tax_legal"
    return list(entries.values())


def block_notes():
    notes = {}
    for line in (DATA / "block_notes.tsv").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            lemma, word, why = line.split("\t")
            notes[(folded(lemma), folded(word))] = why  # word or phrase
    return notes


def longest_match(entry):
    """The longer phrase wins: a sense does not fire inside a sibling sense's longer phrase."""
    for sense in entry["senses"]:
        mine = [tokens(s) for s, _ in sense["replace"]]
        within, edges = [], {"not_next_any": set(), "not_prev_any": set()}
        for other in entry["senses"]:
            if other is sense:
                continue
            for longer, _ in other["replace"]:
                whole = tokens(longer)
                for part in mine:
                    for i in range(len(whole) - len(part) + 1):
                        if len(whole) > len(part) and whole[i:i + len(part)] == part:
                            if longer not in within:
                                within.append(longer)
                            if i + len(part) < len(whole):
                                edges["not_next_any"].add(whole[i + len(part)])
                            if i:
                                edges["not_prev_any"].add(whole[i - 1])
        if within:
            sense["when"]["not_within"] = within
        # The one-word blocks that stood in for these phrases would block too much.
        for key, words in edges.items():
            if key in sense["when"]:
                sense["when"][key] = [w for w in sense["when"][key] if folded(w) not in words]
                if not sense["when"][key]:
                    del sense["when"][key]
    for sense in entry["senses"]:
        if not sense["counterexamples"] and any(k != "allow_gap_tokens" for k in sense["when"]):
            text = next((t for o in entry["senses"] if o is not sense for t in o["examples"]
                         if not sense_matches(sense, t)), None)
            if text:
                sense["counterexamples"] = [text]
                sense.pop("counterexample_needed", None)


def prune_blocks(batches):
    """Keep a blocked neighbour only when a sibling sense flags that phrase or a written reason exists."""
    notes = block_notes()
    for entries in batches.values():
        for entry in entries:
            longest_match(entry)
    senses = [s for entries in batches.values() for e in entries for s in e["senses"]]
    for entries in batches.values():
        for entry in entries:
            for sense in entry["senses"]:
                for key, after in (("not_next_any", True), ("not_prev_any", False)):
                    keep, why = [], {}
                    for word in sense["when"].get(key, []):
                        note = notes.get((folded(entry["lemma"]), folded(word)))
                        if note:
                            why[word] = note
                        keeps = covered(sense, senses, word, after)
                        if not note and not keeps:
                            # The block is also justified when the counterexample shows another meaning there.
                            others = [w for w in sense["when"][key] if folded(w) != folded(word)]
                            without = {**sense, "when": {**sense["when"], key: others or ["#none"]}}
                            shown = next((t for t in sense["counterexamples"] if sense_matches(without, t)), None)
                            if shown:
                                note = why[word] = "other meaning, see counterexample: " + shown
                        if note or keeps:
                            keep.append(word)
                    if keep:
                        sense["when"][key] = keep
                    else:
                        sense["when"].pop(key, None)
                    if why:
                        sense.setdefault("block_notes", {}).update(why)
                for phrase in sense["when"].get("not_within", []):
                    note = notes.get((folded(entry["lemma"]), folded(phrase)))
                    if note:
                        sense.setdefault("block_notes", {})[phrase] = note


if __name__ == "__main__":
    BATCHES.mkdir(parents=True, exist_ok=True)
    compiled = {s.stem: compile_file(s) for s in sorted((STAGING / "authoring").glob("*.txt"))}
    prune_blocks(compiled)
    for name, entries in compiled.items():
        write_json(BATCHES / (name + ".json"), entries)
        print(name)
