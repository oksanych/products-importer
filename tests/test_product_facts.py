import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.models.product import Product, SizeVariant
from src.normalizer.product_facts import (
    _all_size_values,
    _is_large_size,
    _is_size_query_candidate,
    _is_strong_plus_size,
    _large_sizes,
    _size_sort_key,
    detect_facts,
)


def make_product(**overrides):
    defaults = {
        "url": "https://example.test/p1",
        "product_id": "1",
        "name": "Купальник",
        "sku": "SKU1",
        "brand": "",
        "price": "500",
        "currency": "UAH",
        "availability": "",
        "description": "",
        "images": [],
        "characteristics": {},
        "size_table": [SizeVariant(ua_size="44")],
    }
    defaults.update(overrides)
    return Product(**defaults)


class SizePredicateTests(unittest.TestCase):
    def test_is_large_size_boundaries(self):
        cases = [("53", False), ("54", True), ("XL", False), ("XXL", True), ("2XL", True), ("9XL", True)]
        for size, expected in cases:
            with self.subTest(size=size):
                self.assertEqual(_is_large_size(size), expected)

    def test_is_size_query_candidate_boundaries(self):
        cases = [("49", False), ("50", True), ("XL", True), ("L", False)]
        for size, expected in cases:
            with self.subTest(size=size):
                self.assertEqual(_is_size_query_candidate(size), expected)

    def test_is_strong_plus_size_boundaries(self):
        cases = [("55", False), ("56", True), ("3XL", False), ("4XL", True)]
        for size, expected in cases:
            with self.subTest(size=size):
                self.assertEqual(_is_strong_plus_size(size), expected)

    def test_size_sort_key(self):
        self.assertEqual(_size_sort_key("54"), 54)
        self.assertEqual(_size_sort_key("2XL"), 102)
        self.assertEqual(_size_sort_key("XXL"), 102)
        self.assertEqual(_size_sort_key("XXXL"), 103)
        self.assertEqual(_size_sort_key("невідомо"), 0)

    def test_large_sizes_returns_top_three_descending(self):
        product = make_product(
            size_table=[
                SizeVariant(ua_size="50"),
                SizeVariant(ua_size="52"),
                SizeVariant(ua_size="54"),
                SizeVariant(ua_size="56"),
            ]
        )

        self.assertEqual(_large_sizes(product), ["56", "54", "52"])

    def test_all_size_values_normalizes_cyrillic_kh(self):
        product = make_product(size_table=[SizeVariant(ua_size="50", intl_size="2ХL")])

        self.assertIn("2XL", _all_size_values(product))


class DetectFactsTests(unittest.TestCase):
    def test_minimal_product_has_no_facts(self):
        facts = detect_facts(make_product())

        self.assertFalse(facts.has_one_piece)
        self.assertFalse(facts.has_split)
        self.assertFalse(facts.has_push_up)
        self.assertFalse(facts.has_big_sizes)
        self.assertEqual(facts.colors_uk, [])
        self.assertEqual(facts.large_sizes, [])

    def test_negative_characteristic_suppresses_push_up(self):
        product = make_product(
            description="Купальник з ефектом пуш ап",
            characteristics={"Пуш-ап": "ні"},
        )

        self.assertFalse(detect_facts(product).has_push_up)

    def test_push_up_detected_without_negative_characteristic(self):
        product = make_product(description="Купальник з ефектом пуш ап")

        self.assertTrue(detect_facts(product).has_push_up)

    def test_color_detected_from_characteristic(self):
        product = make_product(characteristics={"Колір": "чорний"})

        self.assertEqual(detect_facts(product).colors_uk, ["чорний"])


if __name__ == "__main__":
    unittest.main()
