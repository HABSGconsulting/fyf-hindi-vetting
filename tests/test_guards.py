import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "lexicon"))
import validate_batch as v  # noqa: E402


def entry(lemma, target, *whens):
    return {"lemma": lemma, "senses": [{"when": w, "replace": [[lemma, target]]} for w in (whens or ({},))]}


class Guards(unittest.TestCase):
    def test_stray_postposition(self):
        self.assertTrue(v.stray_postposition("अलावा", "के अतिरिक्त"))
        self.assertFalse(v.stray_postposition("के अलावा", "के अतिरिक्त"))
        self.assertFalse(v.stray_postposition("की बदौलत", "के बल पर"))

    def test_near_duplicate_lemmas(self):
        for a, b, t in (("पहलु", "पहलू", "पक्ष"), ("बर्बाद", "बरबाद", "नष्ट"), ("मर्जी", "मरज़ी", "इच्छा"),
                        ("सबूत", "सुबूत", "प्रमाण"), ("दरसअल", "दरअसल", "वास्तव में")):
            self.assertTrue(v.near_duplicates([entry(a, t), entry(b, t)]), (a, b))
        self.assertFalse(v.near_duplicates([entry("जल्दी", "शीघ्रता"), entry("जल्द", "शीघ्रता")]))

    def test_duplicate_trigger(self):
        self.assertTrue(v.duplicate_triggers(entry("असल", "मूल", {}, {"next_any": ["राशि"]})))
        self.assertFalse(v.duplicate_triggers(entry("असल", "मूल", {"next_any": ["राशि"]},
                                                    {"not_next_any": ["राशि"]})))


if __name__ == "__main__":
    unittest.main()
