#!/usr/bin/env python3
"""Find words that the suggestions would double: "के के", "अनुबंध अनुबंध", "अंश-पूँजी अंश".

Each line is rewritten with every suggestion applied; a new adjacent repeat is a fault. As a script it scans a
consumer checkout and writes the hits to .cache/ only (guide text is never committed): doubles.py /path/to/repo
"""
import json
import re
import sys
from pathlib import Path

from common import BATCHES, CACHE, folded, read_json
from hindi_vetting import staging

SPLIT = re.compile(r"[।॥,;:.!?()|\"“”*\[\]\n—–=+/]")
STEM = re.compile(r"(ओं|ों|ें|एँ)$")


def rewrite(line, findings):
    out, cursor = [], 0
    for finding in findings:
        at = line.find(finding["found"], cursor)
        if at < 0:
            continue
        choice = re.sub(r"\s*\([^)]*\)", "", finding["suggestion"].split(" / ")[0])
        out += [line[cursor:at], choice]
        cursor = at + len(finding["found"])
    return "".join(out) + line[cursor:]


def repeats(line):
    """{(left, right)} adjacent words that say the same thing twice within one phrase."""
    found = set()
    for part in SPLIT.split(folded(line)):
        words = part.split()
        for a, b in zip(words, words[1:]):
            if not re.search(r"[\u0900-\u097f]", a):
                continue
            heads = [STEM.sub("", p) for p in a.split("-")]
            if a == b or ("-" in a and "-" not in b and STEM.sub("", b) in heads):
                found.add((a, b))
    return found


def doubled(text, rules):
    """[(line, rewritten, pair)] for repeats that the suggestions introduce."""
    hits = []
    by_line = {}
    for finding in staging.vet_text(text, rules):
        by_line.setdefault(finding["line"], []).append(finding)
    lines = text.splitlines()
    for number, findings in by_line.items():
        line = lines[number - 1]
        new = rewrite(line, findings)
        old = repeats(line)  # a repeat already in the writer's text is not ours
        if len(repeats(new)) <= len(old):
            continue
        for pair in repeats(new) - old:
            hits.append((line, new, pair))
    return hits


def probes(batches, generic=False):
    """Every example, plus each sense beside the neighbours its conditions ask for."""
    for entry in (e for entries in batches.values() for e in entries):
        for sense in entry["senses"]:
            yield from sense["examples"] + sense.get("counterexamples", [])
            when = sense["when"]
            for source, _ in sense["replace"][:1]:
                yield source
                for word in when.get("prev_any", []):
                    yield f"{word} {source}"
                for word in when.get("next_any", []):
                    yield f"{source} {word}"
                for word in ("के", "की", "से", "में", "पर", "अनुबंध", "अंश", "रूप") if generic else ():
                    yield f"{word} {source}"
                    yield f"{source} {word}"


def main(root):
    rules = staging.load_rules(str(BATCHES))
    hits = []
    for path in sorted(Path(root).rglob("*.hi.md")):
        hits += doubled(path.read_text(encoding="utf-8"), rules)
    CACHE.mkdir(exist_ok=True)
    (CACHE / "doubled.json").write_text(json.dumps(hits, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(hits)} doubled-word hit(s), written to .cache/doubled.json")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    main(sys.argv[1])
