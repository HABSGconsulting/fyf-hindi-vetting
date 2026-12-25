#!/usr/bin/env python3
"""Copy explicitly approved draft entries into hindi_vetting/lexicon/.

    promote.py --init /path/to/guides   list the clean Wave A candidates in staging/approvals.tsv
    promote.py --check                  say what would be written
    promote.py                          write wave_a.json, wave_b.json, wave_c.json

Only rows whose decision is `approve` are promoted. An entry is approved as a whole, with all its senses,
and its fingerprint must still match the draft, so a later edit needs a new approval.
"""
import argparse
import hashlib
import json
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

from common import BATCHES, ROOT, STAGING, read_json, write_json

sys.path.insert(0, str(ROOT))
from doubles import doubled, probes  # noqa: E402
from hindi_vetting import engine  # noqa: E402

APPROVALS = STAGING / "approvals.tsv"
COLUMNS = ["decision", "wave", "lemma", "batch", "fingerprint", "replacements"]
BRACKET = re.compile(r"\([A-Za-z]")
HEADER = """# Lexicon approvals. Nothing is promoted until you change `candidate` to `approve`, row by row or all at once:
#   sed -i 's/^candidate\\t/approve\\t/' staging/approvals.tsv
# then run: python3 scripts/lexicon/promote.py --check
# `reject` or deleting a row leaves the entry out. Do not edit the fingerprint.
"""


def drafts():
    return {(p.name, e["lemma"]): e for p in sorted(BATCHES.glob("*.json")) for e in read_json(p)}


def fingerprint(entry):
    body = json.dumps(entry["senses"], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:12]


def refusals(entry, wave):
    """Why this entry may not enter this wave; empty when it may."""
    senses, why = entry["senses"], []
    if any(s.get("needs_review") for s in senses):
        why.append("needs_review")
    if entry.get("gov_glossary_check"):
        why.append("government check pending")
    if any(s.get("inflection_gap") or s.get("unattested_forms") for s in senses):
        why.append("validation warning")
    if wave == "A":
        if any(s.get("agreement_check") for s in senses):
            why.append("agreement warning")
        if any(BRACKET.search(t) for s in senses for _, t in s["replace"]):
            why.append("bracketed English")
        if entry.get("promotion_wave") == "deferred":
            why.append("deferred")
    return why


def init(guides, out):
    if out.is_file() and any(line.startswith("approve\t") for line in out.read_text(encoding="utf-8").splitlines()):
        raise SystemExit(f"{out} already holds approvals; not overwriting it")
    rules = engine.load_rules(str(BATCHES))
    hits = Counter()  # places per word; a place offering two senses of one word counts once
    for path in Path(guides).rglob("*.hi.md"):
        for finding in engine.vet_text(path.read_text(encoding="utf-8"), rules):
            hits.update({rule.rsplit(".", 1)[0] for rule in finding["rule_id"].split(",")})
    spots = {b["sense"] for b in read_json(STAGING / "blind_spots.json", []) if not b["note"]}
    rows = []
    for (batch, lemma), entry in drafts().items():
        ids = [s["id"] for s in entry["senses"]]
        # 100 or more guide hits puts an entry in wave B, where it is watched first.
        if refusals(entry, "A") or hits[lemma] >= 100 or spots & set(ids):
            continue
        shown = "; ".join(dict.fromkeys(f"{s['replace'][0][0]} → {s['replace'][0][1]}" for s in entry["senses"]))
        rows.append(["candidate", "A", lemma, batch, fingerprint(entry), shown])
    # Rows added by hand for other waves survive a rebuild of the wave A list.
    old = out.read_text(encoding="utf-8").splitlines() if out.is_file() else []
    rows += [r for r in (line.split("\t") for line in old) if len(r) == len(COLUMNS) and r[1] in ("B", "C")]
    out.write_text(HEADER + "\t".join(COLUMNS) + "\n" + "".join("\t".join(r) + "\n" for r in rows), encoding="utf-8")
    print(f"{sum(r[1] == 'A' for r in rows)} wave A candidate(s) written to {out}; none is approved")


def approved(path):
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")]
    if not lines or lines[0].split("\t") != COLUMNS:
        raise SystemExit(f"{path}: the first row must be {' '.join(COLUMNS)}")
    rows = [dict(zip(COLUMNS, line.split("\t"))) for line in lines[1:]]
    return [row for row in rows if row["decision"] == "approve"]


def build(rows):
    """({wave: entries}, errors). Any error means nothing should be written."""
    known, waves, errors, seen = drafts(), {w: [] for w in engine.WAVES}, [], set()
    for row in rows:
        key = (row["batch"], row["lemma"])
        entry = known.get(key)
        if entry is None or key in seen:
            errors.append(f"{row['lemma']}: {'listed twice' if key in seen else 'no such draft'}")
            continue
        seen.add(key)
        if row["fingerprint"] != fingerprint(entry):
            errors.append(f"{row['lemma']}: the draft changed since it was listed; review it again")
        elif row["wave"] not in waves:
            errors.append(f"{row['lemma']}: wave must be A, B or C")
        elif refusals(entry, row["wave"]):
            errors.append(f"{row['lemma']}: refused ({', '.join(refusals(entry, row['wave']))})")
        else:
            waves[row["wave"]].append({**entry, "status": "approved"})
    return waves, errors


def write(waves, out):
    out.mkdir(parents=True, exist_ok=True)
    for wave, entries in waves.items():
        write_json(out / f"wave_{wave.lower()}.json", entries)
    (out / engine.NAMES).write_text((STAGING / engine.NAMES).read_text(encoding="utf-8"), encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--init", metavar="GUIDES", help="write the candidate list; needs a guide checkout")
    parser.add_argument("--approvals", type=Path, default=APPROVALS)
    parser.add_argument("--out", type=Path, default=engine.LEXICON)
    parser.add_argument("--check", action="store_true", help="write nothing")
    args = parser.parse_args(argv)
    if args.init:
        init(args.init, args.approvals)
        return 0
    waves, errors = build(approved(args.approvals))
    if not errors:
        # The promoted set must still pass on its own: a sibling entry it relied on may not be approved.
        with tempfile.TemporaryDirectory() as folder:
            write(waves, Path(folder))
            errors += engine.validate_lexicon(folder)
            if any(waves.values()):
                rules = engine.load_lexicon(folder)[0]
                entries = {"promoted": [e for group in waves.values() for e in group]}
                errors += [f"doubled word {' '.join(pair)}: {line!r} becomes {new!r}"
                           for text in sorted(set(probes(entries))) for line, new, pair in doubled(text, rules)]
    for error in errors:
        print(f"ERROR: {error}")
    counts = ", ".join(f"wave {w}: {len(v)}" for w, v in waves.items())
    if errors:
        print(f"{len(errors)} error(s); nothing written")
        return 1
    if args.check:
        print(f"{counts}. Check only: nothing written.")
    else:
        write(waves, args.out)
        print(f"{counts}. Written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
