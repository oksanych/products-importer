import unittest
from pathlib import Path

from src.app_service import (
    GENERATION_FAILED_MESSAGE,
    INVALID_IMPORT_PRICE_MESSAGE,
    INVALID_COLOR_ID_MESSAGE,
    INVALID_POSITION_TITLE_MESSAGE,
    INVALID_POSITION_TITLE_UKR_MESSAGE,
    INVALID_SEARCH_QUERIES_RU_MESSAGE,
    INVALID_SEARCH_QUERIES_UK_MESSAGE,
    WRONG_DOMAIN_MESSAGE,
    GenerationError,
    InputValidationError,
    generate_from_user_input,
    generate_search_queries_for_user_input,
)
from src.models.product import Product, SizeVariant


class AppServiceTests(unittest.TestCase):
    def test_rejects_wrong_domain(self):
        with self.assertRaises(InputValidationError) as context:
            generate_from_user_input(
                "https://example.com/product.html",
                "65",
                "1000",
                "Купальник жіночий",
                "Купальник жіночий",
            )

        self.assertEqual(context.exception.user_message, WRONG_DOMAIN_MESSAGE)

    def test_rejects_non_https_url(self):
        with self.assertRaises(InputValidationError) as context:
            generate_from_user_input(
                "http://modniy-shopping.com.ua/ua/p3064637917-product.html",
                "65",
                "1000",
                "Купальник жіночий",
                "Купальник жіночий",
            )

        self.assertEqual(context.exception.user_message, WRONG_DOMAIN_MESSAGE)

    def test_rejects_invalid_color_id(self):
        with self.assertRaises(InputValidationError) as context:
            generate_from_user_input(
                "https://modniy-shopping.com.ua/ua/p3064637917-product.html",
                "5",
                "1000",
                "Купальник жіночий",
                "Купальник жіночий",
            )

        self.assertEqual(context.exception.user_message, INVALID_COLOR_ID_MESSAGE)

    def test_rejects_invalid_import_price(self):
        for price in ["", "0", "-1", "abc", "999.50"]:
            with self.subTest(price=price):
                with self.assertRaises(InputValidationError) as context:
                    generate_from_user_input(
                        "https://modniy-shopping.com.ua/ua/p3064637917-product.html",
                        "65",
                        price,
                        "Купальник жіночий",
                        "Купальник жіночий",
                    )

                self.assertEqual(context.exception.user_message, INVALID_IMPORT_PRICE_MESSAGE)

    def test_rejects_empty_position_titles(self):
        cases = [
            ("", "Купальник жіночий", INVALID_POSITION_TITLE_MESSAGE),
            ("Купальник жіночий", " ", INVALID_POSITION_TITLE_UKR_MESSAGE),
        ]
        for position_title, position_title_ukr, expected_message in cases:
            with self.subTest(expected_message=expected_message):
                with self.assertRaises(InputValidationError) as context:
                    generate_from_user_input(
                        "https://modniy-shopping.com.ua/ua/p3064637917-product.html",
                        "65",
                        "1000",
                        position_title,
                        position_title_ukr,
                    )

                self.assertEqual(context.exception.user_message, expected_message)

    def test_rejects_base_position_titles_over_prom_limits(self):
        cases = [
            ("А" * 111, "Купальник жіночий", INVALID_POSITION_TITLE_MESSAGE),
            ("Купальник жіночий", "А" * 131, INVALID_POSITION_TITLE_UKR_MESSAGE),
        ]
        for position_title, position_title_ukr, expected_message in cases:
            with self.subTest(expected_message=expected_message):
                with self.assertRaises(InputValidationError) as context:
                    generate_from_user_input(
                        "https://modniy-shopping.com.ua/ua/p3064637917-product.html",
                        "65",
                        "1000",
                        position_title,
                        position_title_ukr,
                    )

                self.assertEqual(context.exception.user_message, expected_message)

    def test_trims_input_before_generation(self):
        calls = []

        def fake_generator(
            product_url,
            template_path,
            output_dir,
            *,
            color_id,
            price_override,
            position_title,
            position_title_ukr,
            search_queries_uk,
            search_queries_ru,
        ):
            calls.append(
                (
                    product_url,
                    template_path,
                    output_dir,
                    color_id,
                    price_override,
                    position_title,
                    position_title_ukr,
                    search_queries_uk,
                    search_queries_ru,
                )
            )
            return str(Path(output_dir) / "import-products-3064637917.xlsx")

        result = generate_from_user_input(
            "  https://modniy-shopping.com.ua/ua/p3064637917-product.html  ",
            " 65 ",
            " 1000,00 ",
            "  Купальник жіночий  ",
            "  Купальник жіночий українською  ",
            search_queries_uk_raw='[" купальник жіночий ", "Купальник 52", "купальник 52"]',
            search_queries_ru_raw='[" купальник женский "]',
            output_root="output-test",
            generator=fake_generator,
        )

        self.assertEqual(calls[0][0], "https://modniy-shopping.com.ua/ua/p3064637917-product.html")
        self.assertEqual(calls[0][3], "65")
        self.assertEqual(calls[0][4], 1000)
        self.assertEqual(calls[0][5], "Купальник жіночий")
        self.assertEqual(calls[0][6], "Купальник жіночий українською")
        self.assertEqual(calls[0][7], ["купальник жіночий", "Купальник 52"])
        self.assertEqual(calls[0][8], ["купальник женский"])
        self.assertEqual(result.filename, "import-products-3064637917.xlsx")

    def test_empty_search_queries_fall_back_to_auto_generated_values(self):
        calls = []

        def fake_generator(
            product_url,
            template_path,
            output_dir,
            *,
            color_id,
            price_override,
            position_title,
            position_title_ukr,
            search_queries_uk,
            search_queries_ru,
        ):
            calls.append((search_queries_uk, search_queries_ru))
            return str(Path(output_dir) / "import-products-3064637917.xlsx")

        generate_from_user_input(
            "https://modniy-shopping.com.ua/ua/p3064637917-product.html",
            "65",
            "1000",
            "Купальник жіночий",
            "Купальник жіночий",
            search_queries_uk_raw="[]",
            search_queries_ru_raw="",
            output_root="output-test",
            generator=fake_generator,
        )

        self.assertEqual(calls, [(None, None)])

    def test_returns_cleanup_dir_metadata_for_unique_output_dir(self):
        def fake_generator(
            product_url,
            template_path,
            output_dir,
            *,
            color_id,
            price_override,
            position_title,
            position_title_ukr,
            search_queries_uk,
            search_queries_ru,
        ):
            return str(Path(output_dir) / "import-products-3064637917.xlsx")

        result = generate_from_user_input(
            "https://modniy-shopping.com.ua/ua/p3064637917-product.html",
            "65",
            "1000",
            "Купальник жіночий",
            "Купальник жіночий",
            output_root="output-test",
            generator=fake_generator,
        )

        self.assertEqual(result.cleanup_dir, result.path.parent)
        self.assertEqual(result.cleanup_dir.parent, Path("output-test"))

    def test_rejects_invalid_ukrainian_search_queries(self):
        with self.assertRaises(InputValidationError) as context:
            generate_from_user_input(
                "https://modniy-shopping.com.ua/ua/p3064637917-product.html",
                "65",
                "1000",
                "Купальник жіночий",
                "Купальник жіночий",
                search_queries_uk_raw='["' + ("а" * 51) + '"]',
            )

        self.assertEqual(context.exception.user_message, INVALID_SEARCH_QUERIES_UK_MESSAGE)

    def test_rejects_invalid_russian_search_queries(self):
        with self.assertRaises(InputValidationError) as context:
            generate_from_user_input(
                "https://modniy-shopping.com.ua/ua/p3064637917-product.html",
                "65",
                "1000",
                "Купальник жіночий",
                "Купальник жіночий",
                search_queries_ru_raw="not-json",
            )

        self.assertEqual(context.exception.user_message, INVALID_SEARCH_QUERIES_RU_MESSAGE)

    def test_normalizes_import_price_with_zero_decimal_part(self):
        calls = []

        def fake_generator(
            product_url,
            template_path,
            output_dir,
            *,
            color_id,
            price_override,
            position_title,
            position_title_ukr,
            search_queries_uk,
            search_queries_ru,
        ):
            calls.append(price_override)
            return str(Path(output_dir) / "import-products-3064637917.xlsx")

        generate_from_user_input(
            "https://modniy-shopping.com.ua/ua/p3064637917-product.html",
            "65",
            "1000.00",
            "Купальник жіночий",
            "Купальник жіночий",
            output_root="output-test",
            generator=fake_generator,
        )

        self.assertEqual(calls, [1000])

    def test_returns_generated_file_metadata_with_unique_output_dir(self):
        output_dirs = []

        def fake_generator(
            product_url,
            template_path,
            output_dir,
            *,
            color_id,
            price_override,
            position_title,
            position_title_ukr,
            search_queries_uk,
            search_queries_ru,
        ):
            output_dirs.append(output_dir)
            return str(Path(output_dir) / "import-products-3064637917.xlsx")

        first = generate_from_user_input(
            "https://modniy-shopping.com.ua/ua/p3064637917-product.html",
            "65",
            "1000",
            "Купальник жіночий",
            "Купальник жіночий",
            output_root="output-test",
            generator=fake_generator,
        )
        second = generate_from_user_input(
            "https://modniy-shopping.com.ua/ua/p3064637917-product.html",
            "65",
            "1000",
            "Купальник жіночий",
            "Купальник жіночий",
            output_root="output-test",
            generator=fake_generator,
        )

        self.assertNotEqual(output_dirs[0], output_dirs[1])
        self.assertEqual(first.filename, "import-products-3064637917.xlsx")
        self.assertEqual(second.filename, "import-products-3064637917.xlsx")

    def test_wraps_generation_failure_with_friendly_message(self):
        def failing_generator(
            product_url,
            template_path,
            output_dir,
            *,
            color_id,
            price_override,
            position_title,
            position_title_ukr,
            search_queries_uk,
            search_queries_ru,
        ):
            raise RuntimeError("network failed")

        with self.assertLogs("src.app_service", level="ERROR"):
            with self.assertRaises(GenerationError) as context:
                generate_from_user_input(
                    "https://modniy-shopping.com.ua/ua/p3064637917-product.html",
                    "65",
                    "1000",
                    "Купальник жіночий",
                    "Купальник жіночий",
                    generator=failing_generator,
                )

        self.assertEqual(context.exception.user_message, GENERATION_FAILED_MESSAGE)

    def test_generates_search_queries_from_user_input_url(self):
        calls = []

        def fake_parser(product_url):
            calls.append(product_url)
            return Product(
                url=product_url,
                product_id="3064637917",
                name="Роздільний купальник жіночий синій",
                sku="25122",
                brand="Fuba",
                price="763.00",
                description="Бюст з пуш ап.",
                characteristics={"Тип": "Роздільний купальник", "Колір": "Синій"},
                size_table=[SizeVariant("48"), SizeVariant("50")],
            )

        result = generate_search_queries_for_user_input(
            "  https://modniy-shopping.com.ua/ua/p3064637917-product.html  ",
            parser=fake_parser,
        )

        self.assertEqual(calls, ["https://modniy-shopping.com.ua/ua/p3064637917-product.html"])
        self.assertIn("купальник жіночий", result["search_queries_uk"])
        self.assertIn("купальник женский", result["search_queries_ru"])
        self.assertIn("купальник синій", result["search_queries_uk"])
        self.assertIn("купальник синий", result["search_queries_ru"])

    def test_rejects_wrong_domain_for_search_query_generation(self):
        with self.assertRaises(InputValidationError) as context:
            generate_search_queries_for_user_input("https://example.com/product.html")

        self.assertEqual(context.exception.user_message, WRONG_DOMAIN_MESSAGE)

    def test_wraps_search_query_generation_failure_with_friendly_message(self):
        def failing_parser(_product_url):
            raise RuntimeError("network failed")

        with self.assertLogs("src.app_service", level="ERROR"):
            with self.assertRaises(GenerationError) as context:
                generate_search_queries_for_user_input(
                    "https://modniy-shopping.com.ua/ua/p3064637917-product.html",
                    parser=failing_parser,
                )

        self.assertEqual(context.exception.user_message, GENERATION_FAILED_MESSAGE)


if __name__ == "__main__":
    unittest.main()
