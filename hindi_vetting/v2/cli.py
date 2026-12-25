"""hindi-vet-v2: the command line of v2. Exit status: 0 clean, 1 errors found, 2 wrong use or configuration."""
import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .config import LOCAL_NAME, ConfigError, load_local
from .data import _root, load_data, load_profile, source_forms
from .matcher import Checker, vet_file
from .normalize import strict, words


def _parser():
    parser = argparse.ArgumentParser(prog="hindi-vet-v2", description="Check Hindi text against a profile.")
    parser.add_argument("targets", nargs="*", default=["."], help="files or folders (default: the current folder)")
    parser.add_argument("--version", action="version", version=f"hindi-vet-v2 {__version__}")
    parser.add_argument("--profile", default="pure", help="a packaged profile, or the path of a .json profile (default: pure)")
    parser.add_argument("--suffix", default=".hi.md", help="which files to read in folders (default: .hi.md)")
    parser.add_argument("--local-config", metavar="PATH", help=f"repository settings (default: ./{LOCAL_NAME} if it exists)")
    parser.add_argument("--json", action="store_true", help="print findings as JSON")
    parser.add_argument("--report-only", action="store_true", help="exit 0 even when there are errors")
    parser.add_argument("--explain", metavar="WORD", help="show how a word gets its level, and stop")
    parser.add_argument("--validate", action="store_true", help="check the data and every profile, and stop")
    parser.add_argument("--export-legacy", metavar="PATH", help="write a 1.x register made from the data, and stop")
    return parser


def explain(word, checker, stream=None):
    """Print what is known of `word`. False when no entry or name has it."""
    def say(text=""):
        print(text, file=stream or sys.stdout)

    key, found = words(word), False
    for name in checker.data.names:
        if words(name["name"]) == key:
            say(f"{word}: protected {name['kind'].replace('_', ' ')}; never flagged")
            found = True
    for entry in checker.data.entries.values():
        forms = [form for form, _ in source_forms(entry)]
        if key not in map(words, forms):
            continue
        found = True
        same = not entry.get("strict_nukta") or words(word, strict) in [words(f, strict) for f in forms]
        kind, gender = entry["kind"].replace("_", " "), {"m": ", masculine", "f": ", feminine"}.get(entry.get("gender"), "")
        say(f"{word}: {kind} {entry['lemma']} ({entry['id']})")
        if not same:
            say("  not flagged in this spelling: the entry matches only with its nukta")
        say(f"  facts: origin {entry['origin']}, paradigm {entry['paradigm']}{gender}, review {entry['review']['status']}")
        for sense in entry["senses"]:
            cues = "".join(f"; {k.replace('_', ' ')}: {', '.join(sense[k])}" for k in
                           ("before", "after", "not_before", "not_after", "not_within") if k in sense)
            say(f"  sense {sense['id']}: {sense['meaning']} -> {', '.join(sense['to']) or 'nothing to replace'}{cues}")
        for sense in entry.get("protected_senses", ()):
            say(f"  Indic word spelled the same: {sense['meaning']}")
        for step in checker.decisions[entry["id"]].steps:
            say(f"  {step}")
        if entry["id"] in checker.kept.values():
            say("  local configuration: kept as it is")
        say(f"  level: {checker.level(entry['id'])}")
    if not found:
        say(f"{word}: no entry and no protected name has this word, so it is never flagged")
    return found


def _paths(targets, suffix):
    for target in map(Path, targets):
        yield from [target] if target.is_file() else sorted(p for p in target.rglob(f"*{suffix}") if p.is_file())


def main(argv=None):
    parser = _parser()
    args = parser.parse_args(argv)
    if args.validate:
        from .validate import validate
        problems = validate()
        for problem in problems:
            print(f"ERROR: {problem}", file=sys.stderr)
        print(f"Validation: {len(problems)} problem(s) in {len(load_data().entries) if not problems else 'the'} entries")
        sys.exit(1 if problems else 0)
    try:
        data, profile = load_data(), load_profile(args.profile)
    except (OSError, ValueError, KeyError) as error:
        print(f"ERROR: cannot load profile {args.profile!r}: {error}", file=sys.stderr)
        sys.exit(2)
    from .validate import check_file
    path = Path(args.profile) if args.profile.endswith(".json") else _root("profiles") / f"{args.profile}.json"
    problems = [p for p in check_file(path, "profile") if "canonical layout" not in p]
    problems += [f"{path.name}: override for unknown entry {i!r}" for i in ({} if problems else profile["overrides"])
                 if i not in data.entries]
    if problems:
        print(*(f"ERROR: {problem}" for problem in problems), sep="\n", file=sys.stderr)
        sys.exit(2)
    if args.export_legacy:
        from .legacy import compile_register, render
        Path(args.export_legacy).write_text(render(data, profile), encoding="utf-8")
        skipped = compile_register(data, profile)[1]
        for entry_id, why in skipped.items():
            print(f"not in the 1.x register: {data.entries[entry_id]['lemma']} ({entry_id}): {why}")
        print(f"Wrote {args.export_legacy}")
        return
    local = Path(args.local_config or LOCAL_NAME)
    levels, keep, notes, fields = {}, (), [], ()
    try:
        if args.local_config or local.is_file():
            levels, keep, notes, fields = load_local(local, data, profile)
    except ConfigError as error:
        print(*(f"ERROR: {line}" for line in str(error).splitlines()), sep="\n", file=sys.stderr)
        sys.exit(2)
    checker = Checker(data, profile, levels, keep, fields)
    # Overrides are never silent. They go to stderr, so that --json output stays clean.
    for note in notes:
        print(f"LOCAL OVERRIDE: {note}", file=sys.stderr)
    if args.explain is not None:
        explain(args.explain, checker)
        return
    missing = [target for target in args.targets if not Path(target).exists()]
    if missing:
        print(*(f"ERROR: path not found: {target}" for target in missing), sep="\n", file=sys.stderr)
        sys.exit(2)
    files, failed = {}, False
    for path in dict.fromkeys(_paths(args.targets, args.suffix)):
        try:
            findings = vet_file(path, checker)
        except (OSError, UnicodeDecodeError) as error:
            print(f"ERROR: cannot read {path}: {error}", file=sys.stderr)
            failed = True
            continue
        if findings:
            files[str(path)] = findings
    if failed:
        sys.exit(2)
    every = [finding for findings in files.values() for finding in findings]
    errors = sum(finding["level"] == "error" for finding in every)
    if args.json:
        print(json.dumps({"version": __version__, "profile": profile["id"], "local_overrides": notes,
                          "total": len(every), "errors": errors, "files": files}, ensure_ascii=False, indent=2))
    else:
        for name, findings in files.items():
            for f in findings:
                found, notes_ = " ".join(f["found"].split()), "".join(f" [{a}]" for a in f["advisories"])
                print(f"{name}:{f['line']}:{f['column']} {f['level']} [{f['rule']}] '{found}' -> '{f['suggestion']}'{notes_}")
        print(f"{'FAILED' if errors else 'PASSED'}: {errors} error(s), {len(every) - errors} warning/info finding(s)")
    sys.exit(1 if errors and not args.report_only else 0)


if __name__ == "__main__":
    main()
