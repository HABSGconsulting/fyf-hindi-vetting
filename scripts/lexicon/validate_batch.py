#!/usr/bin/env python3
"""Hard gate for draft lexicon batches. Exit code 1 on any failure."""
import json
import sys

from common import BATCHES, GAP_TOKENS, STAGING, folded, loan_hit, origin_indexes, tokens, write_json

ENTRY_KEYS = ("lemma", "origin", "homograph", "domain", "status", "senses", "provenance")
SENSE_KEYS = ("id", "when", "pos", "replace", "alternatives", "agreement_check", "examples", "counterexamples")


def _side_ok(words, position, step, wanted, gaps):
    """Look for one of `wanted` next to `position`, skipping gap words."""
    index = position + step
    while 0 <= index < len(words):
        word = words[index]
        if word in wanted or ("#NUM" in wanted and word.isdigit()):
            return True
        if word not in gaps:
            return False
        index += step
    return False


def sense_matches(sense, text):
    words = tokens(text)
    when = sense.get("when", {})
    gaps = {folded(g) for g in when.get("allow_gap_tokens", [])}
    cond = {k: {folded(w) if w != "#NUM" else w for w in when.get(k, [])}
            for k in ("prev_any", "next_any", "not_prev_any", "not_next_any")}
    for source, _ in sense.get("replace", []):
        parts = tokens(source)
        for start in range(len(words)):
            index, matched = start, 0
            while index < len(words) and matched < len(parts):
                if words[index] == parts[matched]:
                    matched += 1
                elif not (matched and words[index] in gaps):
                    break
                index += 1
            if matched != len(parts) or not parts:
                continue
            end = index - 1
            if cond["prev_any"] and not _side_ok(words, start, -1, cond["prev_any"], gaps):
                continue
            if cond["next_any"] and not _side_ok(words, end, 1, cond["next_any"], gaps):
                continue
            if _side_ok(words, start, -1, cond["not_prev_any"], gaps):
                continue
            if _side_ok(words, end, 1, cond["not_next_any"], gaps):
                continue
            return True
    return False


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
    errors += ["cycle: " + " -> ".join(c) for c in find_cycles(edges)]
    return errors


def load(paths):
    return {p.name: json.loads(p.read_text(encoding="utf-8")) for p in paths}


def main():
    batches = load(sorted(BATCHES.glob("*.json")))
    errors = validate(batches, *origin_indexes())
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
    print(f"inflection warnings: {len(gaps)} sense(s), see staging/inflection_report.json")
    print(f"{len(batches)} batch file(s), {entries} entries, {len(errors)} failure(s)")
    raise SystemExit(1 if errors else 0)


if __name__ == "__main__":
    main()
