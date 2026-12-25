"""The frozen v2 golden set: tests/golden_v2.json. Change a case only when the maintainer changes a ruling."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hindi_vetting.v2.data import Data, load_data, load_profile  # noqa: E402
from hindi_vetting.v2.matcher import AGREEMENT, Checker  # noqa: E402
from hindi_vetting.v2.normalize import loose  # noqa: E402

GOLDEN = json.loads((Path(__file__).parent / "golden_v2.json").read_text(encoding="utf-8"))


def spans(text, item, default=None):
    """(start, end) of the occurrences of item["text"] that the item names."""
    found, at = [], text.find(item["text"])
    while at >= 0:
        found.append((at, at + len(item["text"])))
        at = text.find(item["text"], at + 1)
    nth = item.get("nth", default)
    return found[nth - 1:nth] if nth else found


def checker(case):
    data, profile = load_data(), load_profile("pure")
    if "fixture" in case:
        fixture = GOLDEN["fixtures"][case["fixture"]]
        data = Data({e["id"]: e for e in fixture["entries"]}, fixture["targets"], [])
    overrides = {k: {"level": v, "because": "golden case"} for k, v in case.get("overrides", {}).items()}
    return Checker(data, {**profile, "overrides": overrides})


def problems(case):
    findings = checker(case).check(case["text"], case.get("format", "markdown"))
    where = {(f["start"], f["end"]): f for f in findings}
    out, wanted = [], []
    for item in case["must_flag"]:
        finding = where.get(spans(case["text"], item, 1)[0])
        if not finding:
            out.append(f"not flagged: {item}")
            continue
        wanted.append(finding)
        got = {**finding, "agreement": AGREEMENT in finding["advisories"]}
        out += [f"{key}: wanted {item[key]!r}, got {got[key]!r}" for key in item if key not in ("text", "nth") and got[key] != item[key]]
    for item in case["must_not_flag"]:
        for a, b in spans(case["text"], item):
            out += [f"flagged {f['found']!r} in {item}" for f in findings if f["start"] < b and a < f["end"]]
    if "result" in case:
        text = case["text"]
        for f in sorted(wanted, key=lambda f: -f["start"]):
            text = text[:f["start"]] + f["suggestion"].split(" (")[0] + text[f["end"]:]
        out += [] if text == case["result"] else [f"result: {text!r}"]
    if "same_word" in case and len({loose(w) for w in case["same_word"]}) != 1:
        out.append("keys differ")
    if "different_words" in case and len({loose(w) for w in case["different_words"]}) != len(case["different_words"]):
        out.append("keys collide")
    return out


class GoldenFile(unittest.TestCase):
    def test_ids_are_unique(self):
        ids = [case["id"] for case in GOLDEN["cases"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_expectation_points_into_its_text(self):
        for case in GOLDEN["cases"]:
            for item in case["must_flag"] + case["must_not_flag"]:
                self.assertTrue(spans(case["text"], item), (case["id"], item))
            self.assertTrue(case["must_flag"] or case["must_not_flag"], case["id"])


class Golden(unittest.TestCase):
    """One test per case."""


for _case in GOLDEN["cases"]:
    setattr(Golden, "test_" + _case["id"].replace("-", "_"),
            lambda self, case=_case: self.assertEqual(problems(case), [], case["text"]))


if __name__ == "__main__":
    unittest.main()
