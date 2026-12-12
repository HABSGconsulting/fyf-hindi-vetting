import unittest
import hindi_vetting as h

REG = h.load_register()
def terms(text): return [f["term"] for f in h.vet_text(text, REG)]

class VetTests(unittest.TestCase):
    def test_flags_exact_word(self):
        self.assertIn("साल", terms("हर साल निवेश"))
    def test_flags_inflected_forms(self):
        self.assertIn("साल", terms("कई सालों में"))
    def test_flags_without_nukta(self):
        self.assertIn("ज़्यादा", terms("ज्यादा"))
    def test_flags_precomposed_nukta(self):
        self.assertIn("ज़्यादा", terms("ज़्यादा"))
    def test_exact_only_not_stretched(self):
        self.assertEqual(terms("अगरचे"), [])
    def test_keep_phrase_masked(self):
        self.assertEqual(terms("अवसर लागत"), [])
    def test_frontmatter_and_urls_ignored(self):
        t = "---\ntitle: \"साल\"\n---\nपाठ [लिंक](https://x.in/साल) और (/guides/साल/)\n"
        self.assertEqual(terms(t), [])
    def test_clean_text_passes(self):
        self.assertEqual(terms("फ्यूचर्स सूचकांक से ऊपर क्यों रहता है"), [])

class LocalRegisterTests(unittest.TestCase):
    def test_local_keep_as_is_allows_word(self):
        self.assertIn("साल", [f["term"] for f in h.vet_text("हर साल", REG)])
        merged = h.merge_local(REG, {"keep_as_is": ["साल"]})
        self.assertNotIn("साल", [f["term"] for f in h.vet_text("हर साल", merged)])

    def test_local_extra_rule(self):
        merged = h.merge_local(REG, {"urdu_to_hindi": {"उदाहरणशब्द": "सुझाव"}})
        self.assertIn("उदाहरणशब्द", [f["term"] for f in h.vet_text("यह उदाहरणशब्द है", merged)])

    def test_shared_register_not_mutated(self):
        before = len(REG["keep_as_is"])
        h.merge_local(REG, {"keep_as_is": ["नया"]})
        self.assertEqual(len(REG["keep_as_is"]), before)


if __name__ == "__main__":
    unittest.main()
