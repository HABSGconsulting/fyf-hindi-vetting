#!/usr/bin/env python3
"""Add a validated batch to staging/PROGRESS.md (run after validate_batch.py passes)."""
import subprocess
import sys
from pathlib import Path

from common import BATCHES, STAGING, read_json

name = sys.argv[1]
# Refuse to record a pass unless the validator passes now.
subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("validate_batch.py"))], check=True,
               stdout=subprocess.DEVNULL)
batch = read_json(BATCHES / f"{name}.json")
senses = sum(len(e["senses"]) for e in batch)
review = sum(any(s.get("needs_review") for s in e["senses"]) for e in batch)
path = STAGING / "PROGRESS.md"
text = path.read_text(encoding="utf-8")
head = "|---|---:|---|\n"
end = text.index(head) + len(head)
while text[end:].startswith("| "):
    end = text.index("\n", end) + 1
text = text[:end] + f"| {name} | {len(batch)} | pass |\n" + text[end:]
text += f"\n### {name}: {len(batch)} entries, {senses} senses, {review} need review\n"
text += ", ".join(e["lemma"] for e in batch) + "\n"
path.write_text(text, encoding="utf-8")
print(name, len(batch), senses, review)
