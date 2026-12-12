#!/usr/bin/env python3
"""Self-updating support for the Hindi register.

hindi-learn discover  FILES/DIRS...   find Devanagari words the register has never seen, look up
                                      their origin on Wiktionary, and add Persian/Arabic/Urdu/Turkic
                                      ones to hindi_register.pending.json
hindi-learn promote                   move reviewed pending words into hindi_register.json
hindi-learn bump                      bump the patch version (used by the weekly workflow)

Pending words are reported by `hindi-vet` as warnings (they never fail a build) until a human adds a
Hindi suggestion (or marks the word keep=true) and runs `promote`.
"""
import argparse, datetime, json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

from . import core

PKG = Path(__file__).resolve().parent
PENDING_PATH = PKG / "hindi_register.pending.json"
CACHE_PATH = PKG / "etymology_cache.json"
API = "https://en.wiktionary.org/w/api.php"

FOREIGN = {"fa", "fa-cls", "fa-ir", "ar", "arz", "ur", "tr", "ota", "az", "chg", "trk", "xno-fa"}
NATIVE_PREFIX = ("sa", "inc", "pra", "pli", "hi", "ang-hi")
ETY_TEMPLATES = r"(?:inh|inh\+|bor|bor\+|lbor|slb|ubor|uder|der|der\+|calque|cal|af|affix|com|compound|m|mention|l|link|cog)"
WORD_RX = re.compile(r"[ऀ-ॿ]+")


# ---------- classification (pure, testable offline) ----------

def hindi_section(wikitext):
    m = re.search(r"^==\s*Hindi\s*==\s*$", wikitext, re.M)
    if not m:
        return None
    rest = wikitext[m.end():]
    nxt = re.search(r"^==[^=].*?==\s*$", rest, re.M)
    return rest[: nxt.start()] if nxt else rest


def etymology_text(section):
    m = re.search(r"^===+\s*Etymology(?:\s*\d+)?\s*===+\s*$", section, re.M)
    if not m:
        return ""
    rest = section[m.end():]
    nxt = re.search(r"^===+\s*[^=\n]+===+\s*$", rest, re.M)
    return rest[: nxt.start()] if nxt else rest


def classify_wikitext(wikitext):
    """Return {"class": "foreign"|"native"|"unknown", "origin": code-or-None}."""
    sec = hindi_section(wikitext or "")
    if sec is None:
        return {"class": "unknown", "origin": None}
    ety = etymology_text(sec)
    if not ety.strip():
        return {"class": "unknown", "origin": None}
    for m in re.finditer(r"\{\{\s*" + ETY_TEMPLATES + r"\s*\|\s*hi\s*\|\s*([A-Za-z\-]+)", ety):
        code = m.group(1)
        if code in FOREIGN:
            return {"class": "foreign", "origin": code}
        if code.startswith(NATIVE_PREFIX):
            return {"class": "native", "origin": code}
        return {"class": "other", "origin": code}
    m = re.search(r"\b(?:From|Borrowed from|Learned borrowing from)\s+(?:\[\[)?(Classical Persian|Persian|Arabic|Urdu|Ottoman Turkish|Turkish)", ety)
    if m:
        return {"class": "foreign", "origin": m.group(1)}
    if re.search(r"\b(?:From|Inherited from)\s+(?:\[\[)?(Sanskrit|Prakrit|Old Hindi|Pali)", ety):
        return {"class": "native", "origin": "sa"}
    return {"class": "unknown", "origin": None}


# ---------- network ----------

def fetch_wikitext(word, timeout=20):
    q = urllib.parse.urlencode({"action": "parse", "page": word, "prop": "wikitext", "format": "json",
                                "redirects": 1, "formatversion": 2})
    req = urllib.request.Request(API + "?" + q, headers={"User-Agent": "fyf-hindi-vetting/1.7 (github.com/HABSGconsulting/fyf-hindi-vetting)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.load(r)
    if "error" in data:
        return ""
    return data.get("parse", {}).get("wikitext", "")


# ---------- helpers ----------

def _load(path, default):
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else default


def _save(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def strip_markup(text):
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"\(/[^)]*\)", " ", text)
    return text


def tokens_in(text):
    out = {}
    for w in WORD_RX.findall(strip_markup(text)):
        w = core.norm(w)
        if len(w) >= 3:
            out[w] = out.get(w, 0) + 1
    return out


def known_words(register, pending):
    known = {core.norm(w) for w in register.get("keep_as_is", [])}
    ft = register.get("finance_terms_hi", {})
    known |= {core.norm(str(w)) for w in (ft.keys() if isinstance(ft, dict) else ft)}
    for sec in ("urdu_to_hindi", "stiff_academic"):
        known |= {core.norm(str(w).strip("* ")) for w in register.get(sec, {})}
    known |= {core.norm(w) for w in pending.get("words", {})}
    return known


def stem_variants(w):
    yield w
    for suf in sorted(core.SUFFIXES, key=len, reverse=True):
        if w.endswith(suf) and len(w) - len(suf) >= 2:
            stem = w[: -len(suf)]
            yield stem
            yield stem + "ा"


def discover(files, register=None, pending_path=PENDING_PATH, cache_path=CACHE_PATH,
             limit=1500, network=True, sleep=0.15, min_count=1):
    register = register if register is not None else core.load_register()
    pending = _load(pending_path, {"words": {}})
    cache = _load(cache_path, {})
    known = known_words(register, pending)
    seen = {}
    for f in files:
        try:
            text = Path(f).read_text(encoding="utf-8")
        except Exception:
            continue
        for w, n in tokens_in(text).items():
            e = seen.setdefault(w, {"count": 0, "files": set()})
            e["count"] += n
            e["files"].add(str(f))
    candidates = []
    for w, e in seen.items():
        if e["count"] < min_count:
            continue
        if any(v in known for v in stem_variants(w)):
            continue
        if core.vet_text(w, register):   # already caught by an existing rule
            continue
        candidates.append((w, e))
    candidates.sort(key=lambda x: -x[1]["count"])
    looked = added = 0
    today = datetime.date.today().isoformat()
    for w, e in candidates:
        c = cache.get(w)
        if c is None:
            if not network or looked >= limit:
                continue
            try:
                c = classify_wikitext(fetch_wikitext(w))
            except Exception as ex:                 # network trouble: stop politely, keep what we have
                print(f"lookup stopped at {w!r}: {ex}", file=sys.stderr)
                break
            c["checked"] = today
            cache[w] = c
            looked += 1
            time.sleep(sleep)
        if c["class"] == "foreign":
            pending["words"][w] = {"origin": c["origin"], "suggestion": "", "keep": False,
                                   "seen_in": sorted(e["files"])[:3], "added": today}
            added += 1
    _save(cache_path, cache)
    _save(pending_path, pending)
    return {"candidates": len(candidates), "looked_up": looked, "pending_added": added}


def promote(register_path=core.DEFAULT_REGISTER_PATH, pending_path=PENDING_PATH):
    register = core.load_register(register_path)
    pending = _load(pending_path, {"words": {}})
    moved = {"rules": 0, "keep": 0}
    for w, info in list(pending["words"].items()):
        if info.get("keep"):
            register.setdefault("keep_as_is", []).append(w)
            moved["keep"] += 1
        elif str(info.get("suggestion", "")).strip():
            register.setdefault("urdu_to_hindi", {})[w] = info["suggestion"].strip()
            moved["rules"] += 1
        else:
            continue
        del pending["words"][w]
    register["keep_as_is"] = sorted(set(register.get("keep_as_is", [])))
    Path(register_path).write_text(json.dumps(register, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _save(pending_path, pending)
    return moved


def pending_register(register, pending_path=PENDING_PATH):
    """A register containing only still-undecided pending words, for non-failing warnings."""
    pending = _load(pending_path, {"words": {}})
    rules = {w: (i.get("suggestion") or "(no Hindi alternative chosen yet)")
             for w, i in pending["words"].items() if not i.get("keep")}
    if not rules:
        return None
    return {"urdu_to_hindi": rules, "keep_as_is": list(register.get("keep_as_is", []))}


def bump_patch():
    p = PKG / "core.py"
    src = p.read_text(encoding="utf-8")
    m = re.search(r'__version__ = "(\d+)\.(\d+)\.(\d+)"', src)
    new = f"{m.group(1)}.{m.group(2)}.{int(m.group(3)) + 1}"
    p.write_text(src.replace(m.group(0), f'__version__ = "{new}"'), encoding="utf-8")
    return new


def _expand(targets):
    files = []
    for t in targets:
        p = Path(t)
        if p.is_dir():
            files += [f for f in p.rglob("*") if f.is_file() and f.suffix in (".md", ".html", ".json", ".js", ".yaml", ".yml")]
        elif p.is_file():
            files.append(p)
    return files


def main(argv=None):
    ap = argparse.ArgumentParser(prog="hindi-learn")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("discover"); d.add_argument("targets", nargs="+")
    d.add_argument("--limit", type=int, default=1500); d.add_argument("--offline", action="store_true")
    sub.add_parser("promote"); sub.add_parser("bump")
    a = ap.parse_args(argv)
    if a.cmd == "discover":
        print(json.dumps(discover(_expand(a.targets), limit=a.limit, network=not a.offline)))
    elif a.cmd == "promote":
        print(json.dumps(promote()))
    else:
        print(bump_patch())


if __name__ == "__main__":
    main()
