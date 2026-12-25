"""The frozen v2 golden set: tests/golden_v2.json."""
import json
import unittest
from pathlib import Path

GOLDEN = json.loads((Path(__file__).parent / "golden_v2.json").read_text(encoding="utf-8"))


def spans(text, item, default=None):
    """(start, end) of the occurrences of item["text"] that the item names."""
    found, at = [], text.find(item["text"])
    while at >= 0:
        found.append((at, at + len(item["text"])))
        at = text.find(item["text"], at + 1)
    nth = item.get("nth", default)
    return found[nth - 1:nth] if nth else found


class GoldenFile(unittest.TestCase):
    def test_ids_are_unique(self):
        ids = [case["id"] for case in GOLDEN["cases"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_expectation_points_into_its_text(self):
        for case in GOLDEN["cases"]:
            for item in case["must_flag"] + case["must_not_flag"]:
                self.assertTrue(spans(case["text"], item), (case["id"], item))
            self.assertTrue(case["must_flag"] or case["must_not_flag"], case["id"])


if __name__ == "__main__":
    unittest.main()
