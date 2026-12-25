#!/usr/bin/env python3
import argparse
import json
import re
import sys
from functools import lru_cache
from pathlib import Path

from .schema import folded, rule_forms, validate_register

__version__ = "1.10.2"

MODULE_DIR = Path(__file__).resolve().parent
DEFAULT_REGISTER_PATH = MODULE_DIR / "hindi_register.json"
LOCAL_REGISTER_NAME = "hindi_register.local.json"
PENDING_REGISTER_NAME = "hindi_register.pending.json"
SUFFIXES = ["ियाँ", "ियों", "िया", "ओं", "एँ", "ों", "ें", "ीं", "ो", "े", "ी", "ा", "ए"]
# The hyphen is deliberately not a token character: each part of a compound is checked.
DEV_TOKEN = r"\u0900-\u0963\u0966-\u097f\u200c\u200d"
BOUNDARY_LEFT = rf"(?<![{DEV_TOKEN}])"
BOUNDARY_RIGHT = rf"(?![{DEV_TOKEN}])"


def load_register(register_path=None):
    p = Path(register_path) if register_path else DEFAULT_REGISTER_PATH
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def _merge_rules(base_rules, extra_rules):
    merged = list(base_rules)
    positions = {rule.get("id"): index for index, rule in enumerate(merged) if rule.get("id")}
    for rule in extra_rules:
        rule_id = rule.get("id")
        # A draft must never replace an approved rule that happens to share its id.
        if rule_id and rule_id in positions and not (
            merged[positions[rule_id]].get("status") == "approved" and rule.get("status") != "approved"
        ):
            merged[positions[rule_id]] = rule
        else:
            merged.append(rule)
            if rule_id:
                positions[rule_id] = len(merged) - 1
    return merged


def merge_local(register, local):
    """Merge a repository-local register without mutating the shared register."""
    merged = dict(register)
    for key in ("keep_as_is", "exact_only"):
        merged[key] = list(register.get(key, [])) + list(local.get(key, []))
    for key in ("urdu_to_hindi", "stiff_academic"):
        d = dict(register.get(key, {}))
        d.update(local.get(key, {}))
        merged[key] = d
    merged["rules"] = _merge_rules(register.get("rules", []), local.get("rules", []))
    return merged


@lru_cache(maxsize=4096)
def _norm_form(form):
    return norm(form)


def norm(s):
    """Normalize Unicode and fold only the five Perso-Arabic nukta consonants."""
    return folded(s)


def _active_rules(register, include_drafts=False, domain=None):
    rules = register.get("rules", [])
    selected = []
    for rule in rules:
        if rule.get("status") != "approved" and not include_drafts:
            continue
        domains = rule.get("domains", [])
        if domains and domain not in domains:
            continue
        selected.append(rule)
    return selected


def _form_sources(rule):
    forms = rule_forms(rule)
    if forms:
        return forms
    source = str(rule.get("source", ""))
    if not source:
        return {}
    return {source: str(rule.get("preferred", ""))}


@lru_cache(maxsize=4096)
def _pattern(form, match_type="word"):
    return re.compile(BOUNDARY_LEFT + re.escape(norm(form)) + BOUNDARY_RIGHT)


def _overlaps(span, locked):
    start, end = span
    return any(start < lock_end and lock_start < end for lock_start, lock_end in locked)


def _structured_matches(line, rules, tier, locked):
    candidates = []
    seen = set()
    for rule in rules:
        if rule.get("tier") != tier:
            continue
        for source, target in _form_sources(rule).items():
            if _norm_form(source) not in line:  # cheap test before the regex
                continue
            for match in _pattern(source, rule.get("match_type", "word")).finditer(line):
                key = (match.start(), match.end(), rule.get("id"), source)
                if key in seen or _overlaps(match.span(), locked):
                    continue
                seen.add(key)
                candidates.append((match.start(), match.end(), rule, match.group(0), target))
    candidates.sort(key=lambda item: (-(item[1] - item[0]), item[0], item[2].get("id", "")))
    accepted = []
    for candidate in candidates:
        span = candidate[:2]
        if _overlaps(span, locked):
            continue
        accepted.append(candidate)
        locked.append(span)
    accepted.sort(key=lambda item: item[0])
    return accepted


@lru_cache(maxsize=32)
def _compile_legacy(sections, keep, exact_only):
    """Compile the flat register once. Arguments are tuples so the register contents are the cache key."""
    keep_set = set(keep)
    exact = {norm(word) for word in exact_only}
    by_term = {}
    patterns = []
    for section, items in sections:
        for bad_word, good_word in items:
            clean_bad = bad_word.strip("* ").strip()
            suggestion = good_word.strip()
            if not clean_bad or norm(clean_bad) == norm(suggestion):
                continue
            if not re.search(r"[\u0900-\u097f]", clean_bad) or clean_bad in keep_set:
                continue
            term = norm(clean_bad)
            if term in by_term:
                continue
            by_term[term] = (clean_bad, suggestion, section)
            if term in exact:
                patterns.append(re.escape(term))
            else:
                stem = term[:-1] if term.endswith("\u093e") and len(term) > 2 else term
                patterns.append(re.escape(stem) + "(?:" + "|".join(map(re.escape, SUFFIXES)) + ")?")
    patterns.sort(key=len, reverse=True)
    regex = re.compile(BOUNDARY_LEFT + "(?:" + "|".join(patterns) + ")" + BOUNDARY_RIGHT) if patterns else None
    phrases = sorted({norm(phrase) for phrase in keep_set if phrase}, key=len, reverse=True)
    mask = (
        re.compile(BOUNDARY_LEFT + "(?:" + "|".join(map(re.escape, phrases)) + ")" + BOUNDARY_RIGHT)
        if phrases else None
    )
    return regex, by_term, frozenset(exact), mask


def _compiled(register):
    sections = []
    for section in ("urdu_to_hindi", "stiff_academic"):
        mapping = register.get(section, {})
        if isinstance(mapping, dict):
            sections.append((section, tuple((str(k), str(v)) for k, v in mapping.items())))
    return _compile_legacy(
        tuple(sections),
        tuple(register.get("keep_as_is", [])),
        tuple(register.get("exact_only", [])),
    )


def _legacy_lookup(word, by_term, exact):
    if word in by_term:
        return by_term[word]
    for suffix in sorted(SUFFIXES, key=len, reverse=True):
        if word.endswith(suffix):
            stem = word[:-len(suffix)]
            for candidate in (stem, stem + "\u093e"):
                # An exact_only entry never claims an inflected form.
                if candidate in by_term and candidate not in exact:
                    return by_term[candidate]
    return None


def _mask_line(line, mask, compound_patterns=()):
    """Drop link targets and blank out approved words and phrases, matching them whole only.

    An approved word inside a longer approved compound rule (कानूनी in गैर-कानूनी) is left for that rule.
    """
    clean = re.sub(r"\(https?://[^)]+\)", "", line)
    clean = re.sub(r"\(/[^)]+\)", "", clean)
    clean = norm(clean)
    if not mask:
        return clean
    compounds = [
        match.span()
        for form, pattern in compound_patterns
        if form in clean
        for match in pattern.finditer(clean)
    ]

    def blank(match):
        start, end = match.span()
        inside = any(a <= start and end <= b and (b - a) > (end - start) for a, b in compounds)
        return match.group(0) if inside else " "

    return mask.sub(blank, clean)


def _compound_patterns(register, domain=None):
    return [
        (_norm_form(source), _pattern(source))
        for rule in _active_rules(register, domain=domain)
        if rule.get("match_type") == "phrase"
        for source in _form_sources(rule)
    ]


def _legacy_matches(line, line_no, locked, compiled):
    results = []
    regex, by_term, exact, _mask = compiled
    if not regex:
        return results
    for match in regex.finditer(line):
        if _overlaps(match.span(), locked):
            continue
        legacy = _legacy_lookup(match.group(0), by_term, exact)
        if not legacy:
            continue
        term, suggestion, category = legacy
        locked.append(match.span())
        results.append({
            "line": line_no,
            "term": term,
            "found": match.group(0),
            "suggestion": suggestion,
            "category": category,
            "tier": 1,
            "severity": "error",
            "status": "approved",
            "_start": match.start(),
        })
    return results


def _rule_findings(line, line_no, rules, tier, locked):
    findings = []
    for start, _end, rule, found, target in _structured_matches(line, rules, tier, locked):
        suggestion = target or rule.get("preferred", "")
        if tier == 3:
            suggestion = rule.get("guidance") or suggestion or "संदर्भ के अनुसार वाक्यांश जाँचें"
        findings.append({
            "line": line_no,
            "term": rule.get("source", found),
            "found": found,
            "suggestion": suggestion,
            "category": rule.get("category", "contextual"),
            "rule_id": rule.get("id"),
            "tier": tier,
            "severity": rule.get("severity", "info") if rule.get("status") == "approved" else "info",
            "status": rule.get("status"),
            "_start": start,
        })
    return findings


def _line_findings(line, line_no, register, compiled, include_drafts=False, domain=None):
    rules = _active_rules(register, include_drafts=include_drafts, domain=domain)
    approved = [r for r in rules if r.get("status") == "approved"]
    drafts = [r for r in rules if r.get("status") != "approved" and r.get("action") == "replace"]

    locked = []
    _structured_matches(line, [r for r in approved if r.get("action") == "preserve"], 0, locked)
    preserved = list(locked)
    replace = [r for r in approved if r.get("action") == "replace"]
    findings = _rule_findings(line, line_no, replace, 2, locked)
    findings += _rule_findings(line, line_no, replace, 1, locked)
    # A compound under review outranks the bare words inside it; single-word advice comes last.
    findings += _rule_findings(line, line_no, [r for r in replace if r.get("match_type") == "phrase"], 3, locked)
    findings += _legacy_matches(line, line_no, locked, compiled)
    findings += _rule_findings(line, line_no, [r for r in replace if r.get("match_type") != "phrase"], 3, locked)

    # Drafts are a separate pass: they add information and can never hide an approved finding.
    draft_locked = list(preserved)
    for tier in (2, 1, 3):
        findings += _rule_findings(line, line_no, drafts, tier, draft_locked)

    findings.sort(key=lambda finding: (finding["line"], finding.get("_start", 0)))
    for finding in findings:
        finding.pop("_start", None)
    return findings


def vet_text(text, register=None, include_drafts=False, domain=None):
    reg = register if register is not None else load_register()
    findings = []
    compiled = _compiled(reg)
    compounds = _compound_patterns(reg, domain)
    in_front_matter = False
    for line_no, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if line_no == 1 and stripped == "---":
            in_front_matter = True
            continue
        if in_front_matter:
            if stripped == "---":
                in_front_matter = False
            continue
        masked = _mask_line(line, compiled[3], compounds)
        if not masked.strip():
            continue
        findings.extend(_line_findings(masked, line_no, reg, compiled, include_drafts, domain))
    return findings


def validate_register_data(register):
    errors, warnings = validate_register(register)
    for rule in register.get("rules", []):
        if not isinstance(rule, dict) or rule.get("status") != "approved":
            continue
        examples = rule.get("examples", [])
        counterexamples = rule.get("counterexamples", [])
        if not isinstance(examples, list) or not isinstance(counterexamples, list):
            continue
        for example in examples:
            if not _example_matches_rule(register, rule, example):
                errors.append(f"{rule.get('id')}: example does not match its rule: {example!r}")
        for example in counterexamples:
            if _example_matches_rule(register, rule, example):
                errors.append(f"{rule.get('id')}: counterexample matches its rule: {example!r}")
    return errors, warnings


def _example_matches_rule(register, rule, text):
    if rule.get("action") == "preserve":
        return _rule_matches(rule, text)
    domains = rule.get("domains") or [None]
    return any(
        finding.get("rule_id") == rule.get("id")
        for domain in domains
        for finding in vet_text(text, register, domain=domain)
    )


def _rule_matches(rule, text):
    normalized = norm(text)
    for source in _form_sources(rule):
        if _pattern(source, rule.get("match_type", "word")).search(normalized):
            return True
    return False


def vet_file(filepath, register=None, include_drafts=False, domain=None):
    return vet_text(
        Path(filepath).read_text(encoding="utf-8"),
        register=register,
        include_drafts=include_drafts,
        domain=domain,
    )


def vet_directory(root_dir, register=None, suffix=".hi.md", include_drafts=False, domain=None):
    reg = register if register is not None else load_register()
    result = {}
    for path in sorted(Path(root_dir).rglob(f"*{suffix}")):
        issues = vet_file(path, reg, include_drafts=include_drafts, domain=domain)
        if issues:
            result[str(path)] = issues
    return result


def lookup_finance_term(term_en, register=None):
    reg = register if register is not None else load_register()
    terms = reg.get("finance_terms_hi", {})
    return terms.get(term_en) or next((v for k, v in terms.items() if k.lower() == term_en.lower()), None)


def lookup_context_rule(term_en, register=None):
    reg = register if register is not None else load_register()
    rules = reg.get("context_choice_rules", {})
    return rules.get(term_en) or next((v for k, v in rules.items() if k.lower() == term_en.lower()), None)


def _main_staged(args):
    """Draft rules only, never failing the build. The approved register is not consulted."""
    from . import engine
    try:
        rules = engine.load_rules(args.staging_rules)
    except (OSError, ValueError) as error:
        print(f"ERROR: cannot load staged rules: {error}", file=sys.stderr)
        sys.exit(2)
    found = {}
    for target in map(Path, args.targets):
        paths = [target] if target.is_file() else sorted(target.rglob(f"*{args.suffix}"))
        for path in paths:
            issues = engine.vet_text(path.read_text(encoding="utf-8"), rules)
            if issues:
                found[str(path)] = issues
    total = sum(len(items) for items in found.values())
    if args.json:
        print(json.dumps({"version": __version__, "staged": True, "total": total, "errors": 0, "files": found},
                         ensure_ascii=False, indent=1))
        return
    for filepath, issues in found.items():
        for issue in issues:
            notes = f" [{'; '.join(issue['advisories'])}]" if issue["advisories"] else ""
            print(f"{filepath}:{issue['line']} [staged draft] '{issue['found']}' -> '{issue['suggestion']}'{notes}")
    print(f"STAGED RULES (advisory): {total} finding(s) from {rules.entries} entries")


def _add_lexicon(found, args, local):
    """Add lexicon warnings beside the register findings, which are never changed or removed."""
    from . import engine
    lexicon = engine.load_lexicon(args.lexicon or engine.LEXICON)
    if not lexicon:
        return
    kept = {norm(word) for word in local.get("keep_as_is", [])}
    for target in map(Path, args.targets):
        for path in [target] if target.is_file() else sorted(target.rglob(f"*{args.suffix}")):
            earlier = found.get(str(path), [])
            taken = {}
            for issue in earlier:
                taken.setdefault(issue["line"], []).append(issue.get("found", issue["term"]))
            added = [issue for issue in engine.lexicon_findings(path.read_text(encoding="utf-8"), lexicon, taken)
                     if not {norm(issue["found"]), norm(issue["term"])} & kept]
            if added:
                found[str(path)] = sorted(earlier + added, key=lambda issue: issue["line"])


def main():
    parser = argparse.ArgumentParser(description="Pure Hindi Vetting CLI")
    parser.add_argument("targets", nargs="*", default=["."], help="files and/or directories (default: current directory)")
    parser.add_argument("--register", default=str(DEFAULT_REGISTER_PATH))
    parser.add_argument("--suffix", default=".hi.md")
    parser.add_argument("--json", action="store_true", help="print findings as JSON")
    parser.add_argument("--domain", help="apply domain-scoped rules for this domain")
    parser.add_argument("--include-drafts", action="store_true", help="include draft rules as informational findings")
    parser.add_argument("--pending-register", help="draft rule register (default: hindi_register.pending.json beside --register)")
    parser.add_argument("--report-only", action="store_true", help="report error-severity findings without failing the command")
    parser.add_argument("--validate-register", action="store_true", help="validate rule integrity and examples")
    parser.add_argument("--staging-rules", metavar="PATH", help="opt in: report advisory findings from draft multi-sense batches only")
    parser.add_argument("--no-lexicon", action="store_true", help="flat register only, as in 1.9")
    parser.add_argument("--lexicon", metavar="DIR", help="use promoted lexicon files from DIR instead of the packaged ones")
    parser.add_argument(
        "--local-register",
        default=None,
        help=f"repo-specific exceptions (default: ./{LOCAL_REGISTER_NAME} if it exists)",
    )
    args = parser.parse_args()
    named = [*args.targets, args.local_register, args.pending_register, args.lexicon]
    missing = [name for name in named if name is not None and not Path(name).exists()]
    if missing:
        for name in missing:
            print(f"ERROR: path not found: {name}", file=sys.stderr)
        sys.exit(2)
    if args.staging_rules:
        _main_staged(args)
        return
    reg = load_register(args.register)
    local_path = Path(args.local_register) if args.local_register else Path(LOCAL_REGISTER_NAME)
    local = json.loads(local_path.read_text(encoding="utf-8")) if local_path.is_file() else {}
    if local:
        reg = merge_local(reg, local)
    pending_path = Path(args.pending_register) if args.pending_register else Path(args.register).resolve().parent / PENDING_REGISTER_NAME
    if args.include_drafts:
        if pending_path.is_file():
            pending = load_register(pending_path)
            reg["rules"] = list(reg.get("rules", [])) + list(pending.get("rules", []))
    if args.validate_register:
        errors, warnings = validate_register_data(reg)
        for warning in warnings:
            print(f"WARNING: {warning}", file=sys.stderr)
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"Register validation: {len(errors)} error(s), {len(warnings)} warning(s)")
        if not args.no_lexicon:
            from . import engine
            problems = engine.validate_lexicon(args.lexicon or engine.LEXICON)
            for error in problems:
                print(f"ERROR: lexicon {error}", file=sys.stderr)
            print(f"Lexicon validation: {len(problems)} error(s)")
            errors = errors + problems
        if errors:
            sys.exit(1)
        if not args.targets or args.targets == ["."]:
            return
    found = {}
    pending_warnings = {}
    for target in args.targets:
        path = Path(target)
        if path.is_file():
            issues = vet_file(path, reg, include_drafts=args.include_drafts, domain=args.domain)
            if issues:
                found[str(path)] = issues
        elif path.is_dir():
            found.update(vet_directory(
                path,
                reg,
                suffix=args.suffix,
                include_drafts=args.include_drafts,
                domain=args.domain,
            ))
    from . import learn
    pending_register = learn.pending_register(reg, pending_path=pending_path)
    if pending_register:
        for target in args.targets:
            path = Path(target)
            if path.is_file():
                issues = vet_file(path, pending_register)
                if issues:
                    pending_warnings[str(path)] = issues
            elif path.is_dir():
                pending_warnings.update(vet_directory(path, pending_register, suffix=args.suffix))
        for issues in pending_warnings.values():
            for issue in issues:
                issue["severity"] = "info"
                issue["status"] = "draft"
                issue["category"] = "pending"
    if not args.no_lexicon:
        _add_lexicon(found, args, local)
    total = sum(len(items) for items in found.values())
    errors = sum(1 for items in found.values() for item in items if item.get("severity") == "error")
    if args.json:
        print(json.dumps({
            "version": __version__,
            "total": total,
            "errors": errors,
            "files": found,
            "pending_warnings": pending_warnings,
        }, ensure_ascii=False, indent=1))
    else:
        for filepath, issues in found.items():
            for issue in issues:
                shown = issue.get("found", issue["term"])
                category = issue["category"]
                if issue.get("status") == "draft":
                    category += ", draft"
                print(
                    f"{filepath}:{issue['line']} [{category}] "
                    f"'{shown}' -> '{issue['suggestion']}' ({issue['severity']})"
                )
        for filepath, issues in pending_warnings.items():
            for issue in issues:
                shown = issue.get("found", issue["term"])
                print(
                    f"{filepath}:{issue['line']} [WARNING: new word awaiting review] "
                    f"'{shown}' (not failing the build)"
                )
        if args.report_only:
            print(f"REPORT ONLY: {errors} error(s), {total - errors} warning/info finding(s)")
        else:
            print(f"FAILED: {errors} error(s), {total - errors} warning/info finding(s)" if errors else f"PASSED: 0 errors, {total} warning/info finding(s)")
    sys.exit(1 if errors and not args.report_only else 0)


if __name__ == "__main__":
    main()
