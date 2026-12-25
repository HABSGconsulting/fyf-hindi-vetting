"""Turn today's flat register into draft entries of the new model, and count what a person must decide.

    python3 prototype/import_flat.py [--out DIR]

Paradigms are guessed from spelling and the small gender list; every guess is marked. Nothing here is
approved data. It only measures the size of the migration.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from hv2 import engine  # noqa: E402

DEVANAGARI = set(map(chr, range(0x900, 0x980)))


def genders():
    result = {}
    for line in (ROOT / "scripts/lexicon/data/gender.txt").read_text(encoding="utf-8").splitlines():
        if ":" in line and not line.startswith("#"):
            gender, words = line.split(":", 1)
            result.update({engine.key(w): gender.strip() for w in words.split()})
    return result


GENDERS = genders()


def paradigm(word):
    """(paradigm, how it was decided)."""
    head = word.split()[-1]
    gender = GENDERS.get(engine.key(head))
    if head.endswith("ी"):
        return ("m_ii" if gender == "m" else "f_ii"), "listed" if gender else "guessed"
    if head.endswith("ा"):
        return ("f_aa" if gender == "f" else "m_aa"), "listed" if gender else "guessed"
    return ("f" if gender == "f" else "m"), "listed" if gender else "guessed"


def convert(register, lexicon):
    senses_by_lemma = {engine.key(e["lemma"]): len(e["senses"]) for e in lexicon}
    allowed = {engine.key(w) for w in register["keep_as_is"]}
    entries, queue = [], Counter()
    for section in ("urdu_to_hindi", "stiff_academic"):
        for source, target in register[section].items():
            source = source.strip("* ")
            if not DEVANAGARI.intersection(source):
                queue["English source: needs the English-term rule"] += 1
                continue
            if engine.key(source) in allowed:
                queue["flagged and allowed at once: decide"] += 1
                continue
            reasons = []
            if senses_by_lemma.get(engine.key(source), 1) > 1:
                reasons.append("lexicon already records several senses")
            if "/" in target or "(" in target:
                reasons.append("suggestion is a list or a note, not text to insert")
            clean = target.split(" / ")[0].split(" (")[0].strip() or target
            source_paradigm, source_how = paradigm(source)
            target_paradigm, target_how = paradigm(clean)
            if "guessed" in (source_how, target_how):
                reasons.append("gender not on record")
            queue.update(reasons)
            queue["needs a person" if reasons else "gender on record, one sense"] += 1
            entries.append({
                "id": f"flat-{len(entries)}", "lemma": source,
                "paradigm": "invariant" if " " in source or source in register["exact_only"] else source_paradigm,
                "status": "approved", "level": "error",
                "senses": [{"meaning": "as in register 1.x", "to": [{"lemma": clean, "paradigm": target_paradigm}]}],
                "review": reasons,
            })
    return entries, queue


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, help="write imported.json here")
    args = parser.parse_args()
    register = engine.load(ROOT / "hindi_vetting/hindi_register.json")
    lexicon = engine.load(ROOT / "hindi_vetting/lexicon/wave_a.json")
    entries, queue = convert(register, lexicon)
    print(f"{len(entries)} entries imported")
    for reason, count in queue.most_common():
        print(f"  {count:4}  {reason}")
    problems = engine.validate(entries)
    print(f"{len(problems)} validation problem(s) in the import")
    for problem in problems[:8]:
        print("   ", problem)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "imported.json").write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
