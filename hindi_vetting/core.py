#!/usr/bin/env python3
import argparse, json, re, sys, unicodedata
from pathlib import Path

__version__ = "1.8.0"

DEV_BOUND_L = r"(?<![\u0900-\u097F])"
DEV_BOUND_R = r"(?![\u0900-\u097F])"
MODULE_DIR = Path(__file__).resolve().parent
DEFAULT_REGISTER_PATH = MODULE_DIR / "hindi_register.json"
LOCAL_REGISTER_NAME = "hindi_register.local.json"

def load_register(register_path=None):
    p = Path(register_path) if register_path else DEFAULT_REGISTER_PATH
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)

def merge_local(register, local):
    """Add a repo's own exceptions on top of the shared register without editing it.

    Supported keys in the local file: keep_as_is (list, words this repo approves),
    exact_only (list), urdu_to_hindi and stiff_academic (dicts, extra rules).
    """
    merged = dict(register)
    for key in ("keep_as_is", "exact_only"):
        merged[key] = list(register.get(key, [])) + list(local.get(key, []))
    for key in ("urdu_to_hindi", "stiff_academic"):
        d = dict(register.get(key, {}))
        d.update(local.get(key, {}))
        merged[key] = d
    return merged

def build_rules(register):
    keep_set = set(register.get("keep_as_is", []))
    multi_keep = sorted([w for w in keep_set if " " in w], key=len, reverse=True)
    rules = []
    for section in ("urdu_to_hindi", "stiff_academic"):
        mapping = register.get(section, {})
        if not isinstance(mapping, dict):
            continue
        for bad_word, good_word in mapping.items():
            clean_bad = str(bad_word).strip("* ").strip()
            if not clean_bad or clean_bad == str(good_word).strip():
                continue
            if not re.search(r"[\u0900-\u097F]", clean_bad) or clean_bad in keep_set:
                continue
            rules.append({"term": clean_bad, "suggestion": str(good_word).strip(), "category": section})
    return rules, multi_keep

NUKTA = "\u093c"
# Devanagari endings an inflected form may take after a matched stem (plural, oblique, feminine, etc.)
SUFFIXES = ["ियाँ", "ियों", "िया", "ओं", "एँ", "ों", "ें", "ीं", "ो", "े", "ी", "ा", "ए"]

def norm(s):
    """NFC, expand precomposed nukta letters (U+0958-095F), then drop the nukta so that
    ज़्यादा / ज्यादा and \u095b्यादा all compare equal."""
    s = unicodedata.normalize("NFD", s)          # NFD also decomposes U+0958-095F
    s = unicodedata.normalize("NFC", s.replace(NUKTA, ""))
    return s

_CACHE = {}
def _matcher(register):
    key = id(register)
    if key in _CACHE:
        return _CACHE[key]
    rules, multi_keep = build_rules(register)
    exact = {norm(w) for w in register.get("exact_only", [])}
    by_term, parts = {}, []
    for r in rules:
        t = norm(r["term"])
        if t in by_term:
            continue
        by_term[t] = r
        if t in exact:
            parts.append(re.escape(t))
        else:
            stem = t[:-1] if t.endswith("\u093e") and len(t) > 2 else t
            parts.append(re.escape(stem) + "(?:" + "|".join(map(re.escape, SUFFIXES)) + ")?")
    parts.sort(key=len, reverse=True)
    rx = re.compile(DEV_BOUND_L + "(?:" + "|".join(parts) + ")" + DEV_BOUND_R) if parts else None
    _CACHE[key] = (rx, by_term, [norm(p) for p in multi_keep], rules)
    return _CACHE[key]

def _lookup(word, by_term):
    if word in by_term:
        return by_term[word]
    for suf in sorted(SUFFIXES, key=len, reverse=True):
        if word.endswith(suf):
            stem = word[: -len(suf)]
            for cand in (stem, stem + "\u093e"):
                if cand in by_term:
                    return by_term[cand]
    return None

def vet_text(text, register=None):
    reg = register if register is not None else load_register()
    rx, by_term, multi_keep, _ = _matcher(reg)
    lines = text.splitlines()
    out_lines = []
    in_fm = False
    for idx, line in enumerate(lines, 1):
        s = line.strip()
        if idx == 1 and s == "---":
            in_fm = True; out_lines.append(""); continue
        if in_fm:
            if s == "---": in_fm = False
            out_lines.append(""); continue
        c = re.sub(r"\(https?://[^)]+\)", "", line)
        c = re.sub(r"\(/[^)]+\)", "", c)
        # Mask approved multi-word keep_as_is phrases so their component words are not false-flagged
        for phrase in multi_keep:
            c = c.replace(phrase, " ")
        out_lines.append(c)
    findings = []
    if rx is None:
        return findings
    for line_no, line in enumerate(out_lines, 1):
        if not line.strip(): continue
        n = norm(line)
        for ph in multi_keep:
            n = n.replace(ph, " ")
        for m in rx.finditer(n):
            r = _lookup(m.group(0), by_term)
            if r:
                findings.append({"line": line_no, "term": r["term"], "found": m.group(0), "suggestion": r["suggestion"], "category": r["category"]})
    return findings

def vet_file(filepath, register=None):
    return vet_text(Path(filepath).read_text(encoding="utf-8"), register=register)

def vet_directory(root_dir, register=None, suffix=".hi.md"):
    reg = register if register is not None else load_register()
    res = {}
    for p in sorted(Path(root_dir).rglob(f"*{suffix}")):
        issues = vet_file(p, register=reg)
        if issues: res[str(p)] = issues
    return res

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
    parser.add_argument("--local-register", default=None,
                        help=f"repo-specific exceptions (default: ./{LOCAL_REGISTER_NAME} if it exists)")
    args = parser.parse_args()
    reg = load_register(args.register)
    local_path = Path(args.local_register) if args.local_register else Path(LOCAL_REGISTER_NAME)
    if local_path.is_file():
        reg = merge_local(reg, json.loads(local_path.read_text(encoding="utf-8")))
    found = {}
    for target in args.targets:
        t = Path(target)
        if t.is_file():
            issues = vet_file(t, reg)
            if issues: found[str(t)] = issues
        elif t.is_dir():
            found.update(vet_directory(t, reg, suffix=args.suffix))
    total = sum(len(v) for v in found.values())
    warned = {}
    try:
        from . import learn
        preg = learn.pending_register(reg)
    except Exception:
        preg = None
    if preg:
        for target in args.targets:
            t = Path(target)
            if t.is_file():
                w = vet_file(t, preg)
                if w: warned[str(t)] = w
            elif t.is_dir():
                warned.update(vet_directory(t, preg, suffix=args.suffix))
    if args.json:
        print(json.dumps({"version": __version__, "total": total, "files": found, "pending_warnings": warned}, ensure_ascii=False, indent=1))
    else:
        for fp, issues in found.items():
            for it in issues:
                shown = it.get("found", it["term"])
                print(f"{fp}:{it['line']} [{it['category']}] '{shown}' -> '{it['suggestion']}'")
        for fp, issues in warned.items():
            for it in issues:
                print(f"{fp}:{it['line']} [WARNING: new word awaiting review] '{it.get('found', it['term'])}' (not failing the build)")
        print(f"FAILED: {total} issue(s)" if total else "PASSED: 0 flagged terms")
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()
