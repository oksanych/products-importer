from unittest import TestCase

from src.prom_contract import MAX_SEARCH_QUERIES_LENGTH, MAX_SEARCH_QUERY_WORD_LENGTH
from src.normalizer.tags import TagsValidationError, join_tags, parse_tags_json, sanitize_tags


class TagsTests(TestCase):
    def test_parse_tags_json_returns_clean_unique_values(self):
        self.assertEqual(
            parse_tags_json('[" купальник жіночий ", "купальник 52", "Купальник 52", ""]'),
            ["купальник жіночий", "купальник 52"],
        )

    def test_empty_values_return_none_for_fallback(self):
        self.assertIsNone(parse_tags_json(""))
        self.assertIsNone(parse_tags_json(None))
        self.assertIsNone(parse_tags_json("[]"))

    def test_join_tags_uses_comma_space(self):
        self.assertEqual(
            join_tags(["купальник жіночий", "купальник 52"]),
            "купальник жіночий, купальник 52",
        )

    def test_invalid_json_raises_validation_error(self):
        with self.assertRaises(TagsValidationError):
            parse_tags_json("not-json")

    def test_word_with_50_characters_is_allowed(self):
        tag = "а" * MAX_SEARCH_QUERY_WORD_LENGTH
        self.assertEqual(sanitize_tags([tag]), [tag])

    def test_word_with_51_characters_is_rejected(self):
        with self.assertRaises(TagsValidationError):
            sanitize_tags(["а" * (MAX_SEARCH_QUERY_WORD_LENGTH + 1)])

    def test_field_with_exactly_1024_characters_is_allowed(self):
        values = [f"{index:02d}{'а' * 48}" for index in range(19)]
        values.append("б" * 36)

        joined = join_tags(values)
        self.assertEqual(len(joined), MAX_SEARCH_QUERIES_LENGTH)
        self.assertEqual(sanitize_tags(values), values)

    def test_field_longer_than_1024_characters_is_rejected(self):
        values = [f"tag{i:02d}" for i in range(200)]
        with self.assertRaises(TagsValidationError):
            sanitize_tags(values)
