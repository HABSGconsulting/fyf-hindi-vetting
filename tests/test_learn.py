import json, tempfile, unittest
from pathlib import Path
from hindi_vetting import learn, core

FA = """==Hindi==
===Etymology===
{{bor|hi|fa|بازار}}, from {{der|hi|fa-cls|x}}.
===Noun===
{{hi-noun}}
==Urdu==
"""
SA = """==Hindi==
===Etymology 1===
{{inh|hi|sa|धन}}
===Noun===
x
"""
AR = "==Hindi==\n===Etymology===\nFrom Arabic [[x]].\n===Noun===\n"
class T(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(learn.classify_wikitext(FA)["class"], "foreign")
        self.assertEqual(learn.classify_wikitext(SA)["class"], "native")
        self.assertEqual(learn.classify_wikitext(AR)["class"], "foreign")
        self.assertEqual(learn.classify_wikitext("==English==\nx")["class"], "unknown")
        self.assertEqual(learn.classify_wikitext("")["class"], "unknown")
    def test_discover_and_promote(self):
        d = Path(tempfile.mkdtemp())
        (d/"a.hi.md").write_text("यह शब्दनया है और धन भी।\n", encoding="utf-8")
        cache = d/"cache.json"; pend = d/"pend.json"
        cache.write_text(json.dumps({"शब्दनया": {"class": "foreign", "origin": "fa"}, "धन": {"class": "native"}}), encoding="utf-8")
        res = learn.discover([d/"a.hi.md"], register={"keep_as_is": ["है", "और", "भी", "यह"]}, pending_path=pend, cache_path=cache, network=False)
        data = json.loads(pend.read_text(encoding="utf-8"))
        self.assertIn("शब्दनया", data["words"])
        self.assertNotIn("धन", data["words"])
        data["words"]["शब्दनया"]["suggestion"] = "नवशब्द"
        pend.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        reg = d/"reg.json"; reg.write_text(json.dumps({"keep_as_is": [], "urdu_to_hindi": {}}), encoding="utf-8")
        moved = learn.promote(reg, pend)
        self.assertEqual(moved["rules"], 1)
        self.assertEqual(json.loads(reg.read_text(encoding="utf-8"))["urdu_to_hindi"]["शब्दनया"], "नवशब्द")
        self.assertEqual(json.loads(pend.read_text(encoding="utf-8"))["words"], {})
    def test_pending_register_warns_not_fails(self):
        d = Path(tempfile.mkdtemp()); p = d/"p.json"
        p.write_text(json.dumps({"words": {"शब्दनया": {"suggestion": ""}}}), encoding="utf-8")
        preg = learn.pending_register({"keep_as_is": []}, p)
        self.assertTrue(core.vet_text("यह शब्दनया है", preg))
if __name__ == "__main__": unittest.main()
