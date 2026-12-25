"""Fail when a draft example copies text from the private consumer repository.

Guide text is read into memory only; nothing from it is written or printed. An example leaks when it is
a whole guide line or sentence, or is four or more words long and appears word for word inside one.
Set FYF_GUIDES to the checkout; without one the check is skipped and says so.
"""
import os
import re
from pathlib import Path

from common import tokens

SENTENCE = re.compile(r"[।॥!?|]|\.(?![0-9])")


def guide_dir():
    path = Path(os.environ.get("FYF_GUIDES", "/home/user/fyf-guides"))
    return path if path.is_dir() else None


def leaks(batches, root):
    examples = {}
    for name, entries in batches.items():
        for entry in entries:
            for sense in entry["senses"]:
                for text in sense.get("examples", []) + sense.get("counterexamples", []):
                    examples.setdefault(tuple(tokens(text)), []).append((name, sense["id"], text))
    lengths = {len(k) for k in examples if len(k) >= 4}
    seen = set()
    for path in Path(root).rglob("*.hi.md"):
        for line in path.read_text(encoding="utf-8").splitlines():
            for part in [line, *SENTENCE.split(line)]:
                words = tuple(tokens(part))
                seen.add(words)
                for n in lengths:
                    seen.update(words[i:i + n] for i in range(len(words) - n + 1))
    return [item for key, items in examples.items() if key and key in seen for item in items]
