import unittest

from codemap.citation_validator import extract_citations, validate_citations


class GroupedReferences(unittest.TestCase):
    def test_paths_and_shorthand(self):
        text = "[a.py:1, 2, b.py:3-5, 6, a.py:1]"
        self.assertEqual(extract_citations(text),
                         ["a.py:1", "a.py:2", "b.py:3-5", "b.py:6"])

    def test_repeated_path(self):
        result = validate_citations("[a.py:1, a.py:2]", ["a.py:1", "a.py:2"])
        self.assertEqual(result["exact_matches"], 2)

    def test_mixed_ranges(self):
        result = validate_citations("[a.py:2-3, b.py:9]", ["b.py:9"], "a.py:1-4")
        self.assertTrue(result["passed"])
        self.assertEqual(result["supported_ranges"], 1)

    def test_invalid_component(self):
        for part in ("", "abc", "0", "9-2", "b.py:", "fake.py:8", "a.py:5"):
            with self.subTest(part=part):
                result = validate_citations(f"[a.py:1, {part}]", ["a.py:1"], "a.py:1-4")
                self.assertFalse(result["passed"])

    def test_no_path_inheritance_between_groups(self):
        self.assertFalse(validate_citations("[a.py:1] [1, b.py:2]",
                                            ["a.py:1", "b.py:2"])["passed"])
