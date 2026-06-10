import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.normalizer.search_keywords import _clean_query, _dedupe_and_fit_queries
from src.prom_contract import MAX_SEARCH_QUERIES_LENGTH, MAX_SEARCH_QUERY_WORD_LENGTH


class CleanQueryTests(unittest.TestCase):
    def test_lowercases_and_collapses(self):
        self.assertEqual(_clean_query("  Купальник   Жіночий  "), "купальник жіночий")

    def test_noise_words_drop_query(self):
        for query in ["купальник купити", "купальник розетка", "купальник олх", "купальник мужской"]:
            with self.subTest(query=query):
                self.assertEqual(_clean_query(query), "")

    def test_empty_query(self):
        self.assertEqual(_clean_query("   "), "")


class DedupeAndFitQueriesTests(unittest.TestCase):
    def test_dedupes_case_insensitively(self):
        result = _dedupe_and_fit_queries(["Купальник жіночий", "купальник ЖІНОЧИЙ", "бікіні"])

        self.assertEqual(result, ["купальник жіночий", "бікіні"])

    def test_drops_query_with_overlong_word(self):
        long_word = "к" * (MAX_SEARCH_QUERY_WORD_LENGTH + 1)
        result = _dedupe_and_fit_queries([f"купальник {long_word}", "бікіні"])

        self.assertEqual(result, ["бікіні"])

    def test_budget_skip_and_continue(self):
        # A query that would blow the 1024 budget is skipped, but shorter
        # queries later in the list are still admitted.
        # 20 words of 50 chars + 19 spaces = 1019 chars, leaving room for
        # exactly 3 more chars after the ", " separator.
        big = " ".join("к" * MAX_SEARCH_QUERY_WORD_LENGTH for _ in range(20))
        self.assertEqual(len(big), 1019)
        too_long = "ааааа"  # 1019 + 2 + 5 = 1026 > 1024 — skipped
        short = "ббб"  # 1019 + 2 + 3 = 1024 — still admitted

        result = _dedupe_and_fit_queries([big, too_long, short])

        self.assertEqual(result, [big, short])

    def test_result_never_exceeds_budget(self):
        queries = [f"купальник довгий запит номер {index}" for index in range(200)]
        result = _dedupe_and_fit_queries(queries)

        self.assertLessEqual(len(", ".join(result)), MAX_SEARCH_QUERIES_LENGTH)


if __name__ == "__main__":
    unittest.main()
