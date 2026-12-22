#!/usr/bin/env python3
"""Turn `word|suggestion|alternatives|pos|example` rows into an authoring file.

pos: n noun, a adjective, d adverb, c conjunction, p postposition, v verb. A trailing ! on pos marks
needs_review, a trailing = switches inflection off. Origin comes from Kaikki, else "unverified".
Extra senses with counterexamples are added afterwards with enrich.py.
"""
import sys

from common import STAGING, folded, origin_indexes

POS = {"n": "noun", "a": "adjective", "d": "adverb", "c": "conjunction", "p": "postposition", "v": "verb"}


def main(source, name, domain):
    loan, _ = origin_indexes()
    out = [f"@{domain}"]
    for line in open(source, encoding="utf-8").read().strip().splitlines():
        word, target, alts, code, example = line.split("|")
        flags = ("R" if "!" in code else "") + ("N" if "=" in code else "")
        origin = loan.get(folded(word), ("unverified",))[0]
        out.append("|".join([word, origin, POS[code[0]], f"{word.split('~')[0]}>{target}", alts, flags, "",
                             example, ""]))
    (STAGING / "authoring" / f"{name}.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(name, len(out) - 1)


if __name__ == "__main__":
    main(*sys.argv[1:])
