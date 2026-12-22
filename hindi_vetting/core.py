#!/usr/bin/env python3
import argparse
import json
import re
import sys
from pathlib import Path

from .schema import folded, rule_forms, validate_register

__version__ = "1.9.0"

MODULE_DIR = Path(__file__).resolve().parent
DEFAULT_REGISTER_PATH = MODULE_DIR / "hindi_register.json"
LOCAL_REGISTER_NAME = "hindi_register.local.json"
PENDING_REGISTER_NAME = "hindi_register.pending.json"
SUFFIXES = ["ियाँ", "ियों", "िया", "ओं", "एँ", "ों", "ें", "ीं", "ो", "े", "ी", "ा", "ए"]
DEV_TOKEN = r"\u0900-\u0963\u0966-\u097f\u200c\u200d-"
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
        if rule_id and rule_id in positions:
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


def _pattern(form, match_type="word"):
    value = re.escape(norm(form))
    return BOUNDARY_LEFT + value + BOUNDARY_RIGHT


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
            regex = re.compile(_pattern(source, rule.get("match_type", "word")))
            for match in regex.finditer(line):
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


def _legacy_rules(register):
    keep_set = set(register.get("keep_as_is", []))
    exact = {norm(word) for word in register.get("exact_only", [])}
    by_term = {}
    patterns = []
    for section in ("urdu_to_hindi", "stiff_academic"):
        mapping = register.get(section, {})
        if not isinstance(mapping, dict):
            continue
        for bad_word, good_word in mapping.items():
            clean_bad = str(bad_word).strip("* ").strip()
            suggestion = str(good_word).strip()
            if not clean_bad or norm(clean_bad) == norm(suggestion):
                continue
            if not re.search(r"[\u0900-\u097f]", clean_bad) or clean_bad in keep_set:
                continue
            term = norm(clean_bad)
            if term in by_term:
                continue
            rule = {
                "term": clean_bad,
                "suggestion": suggestion,
                "category": section,
                "tier": 1,
                "severity": "error",
            }
            by_term[term] = rule
            if term in exact:
                patterns.append(re.escape(term))
            else:
                stem = term[:-1] if term.endswith("\u093e") and len(term) > 2 else term
                suffixes = ["ियाँ", "ियों", "िया", "ओं", "एँ", "ों", "ें", "ीं", "ो", "े", "ी", "ा", "ए"]
                patterns.append(re.escape(stem) + "(?:" + "|".join(map(re.escape, suffixes)) + ")?")
    patterns.sort(key=len, reverse=True)
    regex = re.compile(BOUNDARY_LEFT + "(?:" + "|".join(patterns) + ")" + BOUNDARY_RIGHT) if patterns else None
    return regex, by_term


def _legacy_lookup(word, by_term):
    if word in by_term:
        return by_term[word]
    suffixes = ["ियाँ", "ियों", "िया", "ओं", "एँ", "ों", "ें", "ीं", "ो", "े", "ी", "ा", "ए"]
    for suffix in sorted(suffixes, key=len, reverse=True):
        if word.endswith(suffix):
            stem = word[:-len(suffix)]
            for candidate in (stem, stem + "\u093e"):
                if candidate in by_term:
                    return by_term[candidate]
    return None


def _mask_line(line, keep_phrases):
    clean = re.sub(r"\(https?://[^)]+\)", "", line)
    clean = re.sub(r"\(/[^)]+\)", "", clean)
    clean = norm(clean)
    for phrase in sorted(keep_phrases, key=len, reverse=True):
        clean = clean.replace(norm(phrase), " ")
    return clean


def _legacy_matches(line, line_no, locked, register):
    results = []
    legacy_rx, legacy_by_term = _legacy_rules(register)
    if not legacy_rx:
        return results
    for match in legacy_rx.finditer(line):
        if _overlaps(match.span(), locked):
            continue
        legacy = _legacy_lookup(match.group(0), legacy_by_term)
        if not legacy:
            continue
        locked.append(match.span())
        results.append({
            "line": line_no,
            "term": legacy["term"],
            "found": match.group(0),
            "suggestion": legacy["suggestion"],
            "category": legacy["category"],
            "tier": 1,
            "severity": "error",
            "status": "approved",
            "_start": match.start(),
        })
    return results


def _line_findings(line, line_no, register, include_drafts=False, domain=None):
    findings = []
    locked = []
    rules = _active_rules(register, include_drafts=include_drafts, domain=domain)
    preserve = [r for r in rules if r.get("action") == "preserve"]
    _structured_matches(line, preserve, 0, locked)

    structured = [r for r in rules if r.get("action") == "replace"]
    for _start, _end, rule, found, target in _structured_matches(line, structured, 2, locked):
        suggestion = target or rule.get("preferred", "")
        findings.append({
            "line": line_no,
            "term": rule.get("source", found),
            "found": found,
            "suggestion": suggestion,
            "category": rule.get("category", "contextual"),
            "rule_id": rule.get("id"),
            "tier": 2,
            "severity": rule.get("severity", "info") if rule.get("status") == "approved" else "info",
            "status": rule.get("status"),
            "_start": _start,
        })

    for start, _end, rule, found, target in _structured_matches(line, structured, 1, locked):
        findings.append({
            "line": line_no,
            "term": rule.get("source", found),
            "found": found,
            "suggestion": target or rule.get("preferred", ""),
            "category": rule.get("category", "contextual"),
            "rule_id": rule.get("id"),
            "tier": 1,
            "severity": rule.get("severity", "info") if rule.get("status") == "approved" else "info",
            "status": rule.get("status"),
            "_start": start,
        })

    findings.extend(_legacy_matches(line, line_no, locked, register))
    for tier in (3,):
        for start, _end, rule, found, target in _structured_matches(line, structured, tier, locked):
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

    findings.sort(key=lambda finding: (finding["line"], finding.get("_start", 0)))
    for finding in findings:
        finding.pop("_start", None)
    return findings


def vet_text(text, register=None, include_drafts=False, domain=None):
    reg = register if register is not None else load_register()
    findings = []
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
        masked = _mask_line(line, reg.get("keep_as_is", []))
        if not masked.strip():
            continue
        findings.extend(_line_findings(masked, line_no, reg, include_drafts, domain))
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
        if re.search(_pattern(source, rule.get("match_type", "word")), normalized):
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
    parser.add_argument(
        "--local-register",
        default=None,
        help=f"repo-specific exceptions (default: ./{LOCAL_REGISTER_NAME} if it exists)",
    )
    args = parser.parse_args()
    reg = load_register(args.register)
    local_path = Path(args.local_register) if args.local_register else Path(LOCAL_REGISTER_NAME)
    if local_path.is_file():
        reg = merge_local(reg, json.loads(local_path.read_text(encoding="utf-8")))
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
