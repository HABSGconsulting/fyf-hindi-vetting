#!/usr/bin/env python3
"""Hard gate for draft lexicon batches. Exit code 1 on any failure."""
import json
import sys

from common import BATCHES, GAP_TOKENS, STAGING, folded, loan_hit, origin_indexes, tokens, write_json
from doubles import doubled, probes
from leak_guard import guide_dir, leaks
from hindi_vetting.engine import matched_spans, vet_text, Rules, load_rules

ENTRY_KEYS = ("lemma", "origin", "homograph", "domain", "status", "senses", "provenance")
SENSE_KEYS = ("id", "when", "pos", "replace", "alternatives", "agreement_check", "examples", "counterexamples")


def sense_matches(sense, text):
    return any(True for _ in matched_spans(sense, tokens(text)))


def trivial_counterexample(sense, text):
    """True when the text is an example with a replacement swapped in, or nearly so."""
    words = set(tokens(text))
    for example in sense.get("examples", []):
        for source, target in sense.get("replace", []):
            if source in example:
                swapped = set(tokens(example.replace(source, target)))
                if swapped and len(words & swapped) / len(words | swapped) >= 0.6:
                    return True
    return False


def overlaps(entry):
    """Pairs of sense ids where one sense also fires on a sibling's example or source phrase."""
    found = []
    for a in entry.get("senses", []):
        for b in entry.get("senses", []):
            if a is b:
                continue
            texts = list(b.get("examples", []))
            needs = any(b.get("when", {}).get(k) for k in ("prev_any", "next_any", "earlier_any"))
            phrases = [] if needs else [s for s, _ in b.get("replace", []) if len(tokens(s)) > 1]
            # A bare phrase has no context, so only senses without required context are tested against it.
            if not any(a.get("when", {}).get(k) for k in ("prev_any", "next_any", "earlier_any")):
                texts += phrases
            hit = next((t for t in texts if sense_matches(a, t)), None)
            if hit:
                found.append((a["id"], b["id"], hit))
    return found


POSTPOSITION_BLOCKS = {folded(w) for w in "का के की को से में पर तक".split()}


def by_token(senses):
    """{source token: senses that use it}, built once per list so coverage checks stay linear."""
    if id(senses) not in _INDEX:
        index = {}
        for sense in senses:
            for token in {t for source, _ in sense.get("replace", []) for t in tokens(source)}:
                index.setdefault(token, []).append(sense)
        _INDEX[id(senses)] = (senses, index)
    return _INDEX[id(senses)][1]


_INDEX = {}


def covered(sense, senses, word, after):
    """True when another sense flags the blocked phrase, including the blocked sense's own word."""
    for source, _ in sense.get("replace", []):
        own = set(tokens(source))
        phrase = f"{source} {word}" if after else f"{word} {source}"
        index = by_token(senses)
        for other in (o for token in own for o in index.get(token, ())):
            if other is not sense and sense_matches(other, phrase):
                return True
    return False


def blind_spots(batches):
    """Blocked neighbours that no sense covers, so the phrase is never flagged at all."""
    senses = [s for entries in batches.values() for e in entries for s in e["senses"]]
    found = []
    for name, entries in batches.items():
        for entry in entries:
            for sense in entry["senses"]:
                for key, after in (("not_next_any", True), ("not_prev_any", False)):
                    missing = []
                    for word in sense.get("when", {}).get(key, []):
                        if not covered(sense, senses, word, after):
                            missing.append(word)
                    # Inflections of one blocked word count once.
                    groups = {}
                    for word in missing:
                        groups.setdefault(folded(word)[:3], []).append(word)
                    for words in groups.values():
                        found.append({"batch": name, "sense": sense["id"], "side": "before" if after else "after",
                                      "words": words,
                                      "postposition": folded(words[0]) in POSTPOSITION_BLOCKS,
                                      "note": sense.get("block_notes", {}).get(words[0])})
                for phrase in sense.get("when", {}).get("not_within", []):
                    if not any(sense_matches(o, phrase) for o in senses if o is not sense):
                        found.append({"batch": name, "sense": sense["id"], "side": "within", "words": [phrase],
                                      "postposition": False, "note": sense.get("block_notes", {}).get(phrase)})
    return found


def find_cycles(edges):
    state, cycles = {}, []

    def visit(node, path):
        state[node] = 1
        for nxt in edges.get(node, ()):
            if state.get(nxt) == 1:
                cycles.append(path[path.index(nxt):] + [nxt] if nxt in path else [node, nxt])
            elif not state.get(nxt):
                visit(nxt, path + [nxt])
        state[node] = 2

    sys.setrecursionlimit(10000)
    for node in list(edges):
        if not state.get(node):
            visit(node, [node])
    return cycles


def cross_overlaps(batches):
    """(winner id, other id, text): another entry's sense collides with a sense on its own example.

    Global longest match resolves a shorter match lying inside a longer one. Anything else
    (equal length, partial overlap, or the other entry being longer) is a real conflict.
    """
    senses = [(e["lemma"], s) for entries in batches.values() for e in entries for s in e["senses"]]
    index = {}
    for i, (_, sense) in enumerate(senses):
        for source, _target in sense.get("replace", []):
            index.setdefault(tokens(source)[0], set()).add(i)
    found = []
    for lemma, sense in senses:
        for text in sense.get("examples", []):
            words = tokens(text)
            mine = list(matched_spans(sense, words))
            for i in sorted({i for w in words for i in index.get(w, ())}):
                other_lemma, other = senses[i]
                if other_lemma == lemma:
                    continue
                for a, z in matched_spans(other, words):
                    clash = [(x, y) for x, y in mine if a <= y and x <= z]
                    if clash and not any(x <= a and z <= y and y - x > z - a for x, y in mine):
                        found.append((sense["id"], other["id"], text))
                        break
    return found


LEADING = {folded(w) for w in "के की का को से में".split()}


def edit_distance(a, b):
    """Edits between two words; swapping two neighbouring letters counts as one."""
    rows = [list(range(len(b) + 1))]
    for i in range(1, len(a) + 1):
        row = [i]
        for j in range(1, len(b) + 1):
            best = min(rows[i - 1][j] + 1, row[j - 1] + 1, rows[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                best = min(best, rows[i - 2][j - 2] + 1)
            row.append(best)
        rows.append(row)
    return rows[-1][-1]


def skeleton(word):
    """A lemma without spacing, hyphen, virama or vowel length."""
    return folded(word).translate(str.maketrans("ीूईऊ", "िुइउ", " -\u094d"))


# One letter apart with one replacement, yet two different words.
DISTINCT = {frozenset(folded(w) for w in pair.split()) for pair in ("नक़द नक़दी", "जल्दी जल्द")}


def near_duplicates(entries):
    """Pairs of lemmas that look like one word spelled two ways: the same skeleton, or one edit apart and
    replaced by the same word."""
    seen = [(e["lemma"], skeleton(e["lemma"]), folded(e["senses"][0]["replace"][0][1])) for e in entries if e["senses"]]
    return [(a, b) for i, (a, ka, ta) in enumerate(seen) for b, kb, tb in seen[i + 1:]
            if frozenset((folded(a), folded(b))) not in DISTINCT and (ka == kb or (ta == tb and min(len(a), len(b)) > 3 and edit_distance(folded(a), folded(b)) == 1))]


def duplicate_triggers(entry):
    """Sources that two senses share when one has no condition or both have the same ones."""
    seen, found = {}, []
    for sense in entry["senses"]:
        when = {k: sorted(v) for k, v in sense.get("when", {}).items() if k != "allow_gap_tokens"}
        for source in {folded(s) for s, _ in sense.get("replace", [])}:
            if any(not when or not other or when == other for other in seen.get(source, [])):
                found.append(source)
            seen.setdefault(source, []).append(when)
    return found


def stray_postposition(source, target):
    """A replacement that opens with a postposition the source lacks would double it in the sentence."""
    first = tokens(target)[:1]
    opening = tokens(source)[:1]
    return bool(first) and first[0] in LEADING and not (opening and opening[0] in LEADING)


def validate(batches, loan, indic):
    """batches: {name: [entries]}. Returns a list of error strings."""
    errors, lemmas, ids, edges, sources = [], {}, {}, {}, {}
    for name, entries in batches.items():
        for entry in entries:
            where = f"{name}: {entry.get('lemma', '?')}"
            errors += [f"{where}: missing {k}" for k in ENTRY_KEYS if k not in entry]
            if entry.get("status") not in ("draft", "approved"):
                errors.append(f"{where}: status must be draft or approved")
            if {"gloss", "glosses"} & set(entry.get("provenance", {})):
                errors.append(f"{where}: provenance must not carry dictionary glosses")
            key = folded(entry.get("lemma", ""))
            if key in lemmas:
                errors.append(f"{where}: duplicate lemma (also in {lemmas[key]})")
            lemmas[key] = name
            if not entry.get("senses"):
                errors.append(f"{where}: no senses")
            errors += [f"{where}: duplicate source trigger {t}" for t in duplicate_triggers(entry)]
            errors += [f"{where}: overlap: {a} also fires on {b}: {t}" for a, b, t in overlaps(entry)]
            for sense in entry.get("senses", []):
                sid = sense.get("id", "?")
                here = f"{where} [{sid}]"
                errors += [f"{here}: missing {k}" for k in SENSE_KEYS if k not in sense]
                if sid in ids:
                    errors.append(f"{here}: duplicate sense id")
                ids[sid] = name
                if sense.get("when", {}).get("allow_gap_tokens") != GAP_TOKENS:
                    errors.append(f"{here}: allow_gap_tokens must be {GAP_TOKENS}")
                allowed = {folded(t) for t in sense.get("borrowed_exception", {}).get("tokens", [])}
                if "borrowed_exception" in sense and not sense["borrowed_exception"].get("reason"):
                    errors.append(f"{here}: borrowed_exception needs a reason")
                for source, target in sense.get("replace", []):
                    owner = sources.setdefault(folded(source).replace("-", " "), key)
                    if owner != key:
                        errors.append(f"{here}: source {source} already belongs to another entry")
                    if stray_postposition(source, target):
                        errors.append(f"{here}: '{target}' adds a postposition that '{source}' does not have")
                    if folded(source) == folded(target):
                        errors.append(f"{here}: source equals target: {source}")
                    edges.setdefault(folded(source), set()).add(folded(target))
                for target in [t for _, t in sense.get("replace", [])] + sense.get("alternatives", []):
                    for token in tokens(target):
                        hit = loan_hit(token, loan, indic)
                        if hit and token not in allowed:
                            errors.append(f"{here}: loanword {token} ({loan[hit][0]}) in '{target}'")
                if not sense.get("replace"):
                    errors.append(f"{here}: no replace pairs")
                for key_name, expected in (("examples", True), ("counterexamples", False)):
                    if not sense.get(key_name):
                        conditional = any(k != "allow_gap_tokens" for k in sense.get("when", {}))
                        if expected or conditional or not sense.get("counterexample_needed"):
                            errors.append(f"{here}: no {key_name}")
                    for text in sense.get(key_name, []):
                        if sense_matches(sense, text) != expected:
                            problem = "does not match" if expected else "matches"
                            errors.append(f"{here}: {key_name[:-1]} {problem}: {text}")
                        if not expected and trivial_counterexample(sense, text):
                            errors.append(f"{here}: trivial counterexample: {text}")
    every = [e for entries in batches.values() for e in entries]
    errors += [f"near-duplicate lemmas: {a} / {b}" for a, b in near_duplicates(every)]
    errors += [f"cross-entry overlap: {a} and {b}: {t}" for a, b, t in cross_overlaps(batches)]
    rules = Rules([e for entries in batches.values() for e in entries])
    for entries in batches.values():
        for entry in entries:
            for sense in entry.get("senses", []):
                for text in sense.get("examples", []):
                    if not any(sense["id"] in f["rule_id"].split(",") for f in vet_text(text, rules)):
                        errors.append(f"{sense['id']}: engine does not report it on: {text}")
    errors += ["cycle: " + " -> ".join(c) for c in find_cycles(edges)]
    return errors


def load(paths):
    return {p.name: json.loads(p.read_text(encoding="utf-8")) for p in paths}


def main():
    batches = load(sorted(BATCHES.glob("*.json")))
    errors = validate(batches, *origin_indexes())
    rules = load_rules(str(BATCHES))
    for line, new, pair in (hit for text in sorted(set(probes(batches))) for hit in doubled(text, rules)):
        errors.append(f"doubled word {' '.join(pair)}: {line!r} becomes {new!r}")
    root = guide_dir()
    if root:
        found = leaks(batches, root)
        errors += [f"{name}: {sid}: example copies guide text" for name, sid, _ in found]
        print(f"guide leak check: {len(found)} hit(s)")
    else:
        print("guide leak check: skipped, no guide checkout")
    for error in errors:
        print(error)
    entries = sum(len(v) for v in batches.values())
    gaps = [{"batch": n, "lemma": e["lemma"], "sense": s["id"], "reason": s["inflection_gap"]}
            for n, v in batches.items() for e in v for s in e["senses"] if s.get("inflection_gap")]
    write_json(STAGING / "inflection_report.json", gaps)
    odd = [{"batch": n, "sense": s["id"], "forms": s["unattested_forms"]}
           for n, v in batches.items() for e in v for s in e["senses"] if s.get("unattested_forms")]
    write_json(STAGING / "unattested_forms.json", odd)
    print(f"forms not in Kaikki tables: {len(odd)} sense(s), marked needs_review")
    blind = blind_spots(batches)
    write_json(STAGING / "blind_spots.json", blind)
    open_spots = [b for b in blind if not b["note"]]
    print(f"blocked phrases no sense covers: {len(open_spots)} without a note "
          f"({sum(b['postposition'] for b in open_spots)} bare postpositions), see staging/blind_spots.json")
    print(f"inflection warnings: {len(gaps)} sense(s), see staging/inflection_report.json")
    print(f"{len(batches)} batch file(s), {entries} entries, {len(errors)} failure(s)")
    raise SystemExit(1 if errors else 0)


if __name__ == "__main__":
    main()
