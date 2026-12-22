#!/usr/bin/env python3
"""Fetch reference sources into .cache/ (never committed) and record what was reachable."""
import datetime
import hashlib
import subprocess
import urllib.request

from common import CACHE, STAGING, write_json

SOURCES = [
    {"id": "kaikki-hindi", "url": "https://kaikki.org/dictionary/Hindi/kaikki.org-dictionary-Hindi.jsonl",
     "file": "kaikki-hi.jsonl", "license": "CC BY-SA and GFDL (Wiktionary)", "note": "URL not verified"},
    {"id": "padkosh-seed", "url": "https://raw.githubusercontent.com/is-it-ayush/padkosh/main/data/seed.sql",
     "file": "padkosh_seed.sql", "license": "terms (c) CSTT, MoE GoI; MIT covers the code only",
     "note": "OCR-derived: verify spelling; used as a match flag only"},
    {"id": "indic-glossaries", "url": "https://github.com/AI4Bharat/Indic-Glossaries", "git": True,
     "file": "Indic-Glossaries", "license": "datasets CC BY 4.0, code MIT"},
    {"id": "cstt-portal", "url": "https://cstt.education.gov.in/", "probe": True},
    {"id": "rajbhasha-portal", "url": "https://rajbhasha.gov.in/", "probe": True},
    {"id": "wiktionary", "url": "https://en.wiktionary.org/", "probe": True},
]


def fetch(source):
    record = {key: source[key] for key in ("id", "url", "license", "note") if key in source}
    record["checked"] = datetime.date.today().isoformat()
    target = CACHE / source["file"] if "file" in source else None
    try:
        if source.get("git"):
            if not target.is_dir():
                subprocess.run(["git", "clone", "-q", "--depth", "1", source["url"], str(target)],
                               check=True, capture_output=True, timeout=300)
            record["commit"], record["commit_date"] = subprocess.run(
                ["git", "-C", str(target), "log", "-1", "--format=%H %cs"],
                check=True, capture_output=True, text=True).stdout.split()
            record["data_files"] = sorted(
                str(p.relative_to(target)) for p in target.rglob("*")
                if p.is_file() and p.suffix in (".csv", ".tsv", ".json", ".xlsx", ".txt"))
        elif source.get("probe"):
            urllib.request.urlopen(source["url"], timeout=20).close()
        elif not target.is_file():
            with urllib.request.urlopen(source["url"], timeout=120) as response:
                partial = target.with_suffix(".part")
                with open(partial, "wb") as handle:
                    while chunk := response.read(1 << 20):
                        handle.write(chunk)
                partial.rename(target)
        if target and target.is_file():
            record["bytes"] = target.stat().st_size
            record["sha256"] = hashlib.sha256(target.read_bytes()).hexdigest()
        record["status"] = "reachable"
    except Exception as error:  # one attempt per source, recorded and moved past
        record["status"] = "blocked"
        record["error"] = f"{type(error).__name__}: {error}"[:200]
    return record


if __name__ == "__main__":
    CACHE.mkdir(exist_ok=True)
    records = [fetch(source) for source in SOURCES]
    write_json(STAGING / "SOURCE_MANIFEST.json", {"sources": records})
    for record in records:
        print(record["id"], record["status"], record.get("bytes", ""), record.get("error", ""))
