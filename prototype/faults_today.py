"""Reproduce matching and grammar faults of the shipped 1.10 checker. Exit status is always 0.

    python3 prototype/faults_today.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import hindi_vetting as h  # noqa: E402
from hindi_vetting import core, engine  # noqa: E402

REG = h.load_register()
LEX = engine.load_lexicon()


def errors(text):
    return [(f["found"], f["suggestion"]) for f in h.vet_text(text, REG)]


def warnings(text):
    return [(f["found"], f["suggestion"]) for f in engine.lexicon_findings(text, LEX)]


def show(title, text, fn=errors):
    print(f"{title:44} {text!r:40} -> {fn(text)}")


print("Look-alike words reported as errors")
for text in ("चाँदी का भाव", "उसका साला आया", "कश्मीर की वादी", "जामा मस्जिद", "अमीर खुसरो"):
    show("  different word or proper name", text)
print("Real forms that are missed")
for text in ("कई गलतियाँ", "दिलों में", "इन्तज़ार", "इंत\u200dज़ार"):
    show("  plural or spelling variant", text)
print("Suggestions that break grammar or sense")
for text in ("के बावजूद", "मेरा इंतज़ार", "उसकी जगह", "आपका हाल", "हाल में हुआ"):
    show("  replacing gives wrong Hindi", text)
print("Documents")
show("  relative link is checked", "[क](../साल/a.md)")
show("  code is checked", "`साल`")
show("  waiver ignored by the register", "साल <!-- hindi-ok: साल -->")
show("  unclosed front matter hides everything", "---\nसाल")
show("  byte-order mark exposes front matter", "\ufeff---\ntitle: साल\n---")
print("Data that the checker never reads")
show("  finance_terms_hi", "Payslip and Return")
print("Library and command line differ")
show("  library (no lexicon)", "दस्तावेज़")
show("  command line also runs", "दस्तावेज़", warnings)
shadowed = [e for e in LEX[0].index if errors(e)]
print(f"Lexicon first words already claimed by the register: {len(shadowed)} of {len(LEX[0].index)}")
print("Words both flagged and allowed:",
      sorted({core.norm(k) for k in REG['urdu_to_hindi']} & {core.norm(k) for k in REG['keep_as_is']}))
