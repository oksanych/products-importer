import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.prom_contract import (
    MAX_CHARACTERISTICS_PER_PRODUCT,
    MUST_BE_EMPTY_COLUMNS,
    VARIANT_SIZE_CHARACTERISTIC,
)
from src.validation.validator import validate_rows


class ValidationTests(unittest.TestCase):
    def base_row(self):
        return {
            "Назва_позиції": "Купальник жіночий 48",
            "Назва_позиції_укр": "Купальник жіночий 48",
            "Ціна": "763.00",
            "Валюта": "UAH",
            "Посилання_зображення": "https://images.prom.ua/example.jpg",
            "Унікальний_ідентифікатор": "",
            "Ідентифікатор_товару": "modniy-1-48",
            "ID_групи_різновидів": "123",
            "Оптова_ціна": "",
            "Мінімальне_замовлення_опт": "",
            "Подарунки": "",
            "ID_Подарунків": "",
            "Супутні": "",
            "ID_Супутніх": "",
            "_characteristics": [(VARIANT_SIZE_CHARACTERISTIC, "", "48")],
        }

    def test_accepts_valid_rows(self):
        validate_rows([self.base_row()])

    def test_rejects_missing_images(self):
        row = self.base_row()
        row["Посилання_зображення"] = ""

        with self.assertRaises(ValueError):
            validate_rows([row])

    def test_rejects_non_numeric_variant_group_id(self):
        row = self.base_row()
        row["ID_групи_різновидів"] = "modniy-1"

        with self.assertRaises(ValueError):
            validate_rows([row])

    def test_rejects_forbidden_service_code(self):
        row = self.base_row()
        row["Назва_позиції"] = "Купальник Fuba 25122 48"

        with self.assertRaises(ValueError):
            validate_rows([row])

    def test_service_code_variants(self):
        cases = [
            ("Купальник Fuba 25122-5 48", True),
            ("Купальник fuba 25122 48", False),
            ("Купальник Fuba 251 48", False),
        ]
        for title, should_fail in cases:
            with self.subTest(title=title):
                row = self.base_row()
                row["Опис"] = title
                if should_fail:
                    with self.assertRaisesRegex(ValueError, "service code"):
                        validate_rows([row])
                else:
                    validate_rows([row])

    def test_rejects_each_must_be_empty_column(self):
        for column in MUST_BE_EMPTY_COLUMNS:
            with self.subTest(column=column):
                row = self.base_row()
                row[column] = "щось"
                with self.assertRaisesRegex(ValueError, "should be empty"):
                    validate_rows([row])

    def test_accepts_exactly_max_characteristics(self):
        row = self.base_row()
        extra = [(f"Характеристика {index}", "", "значення") for index in range(MAX_CHARACTERISTICS_PER_PRODUCT - 1)]
        row["_characteristics"] = [*extra, (VARIANT_SIZE_CHARACTERISTIC, "", "48")]

        validate_rows([row])

    def test_rejects_too_many_characteristics(self):
        row = self.base_row()
        extra = [(f"Характеристика {index}", "", "значення") for index in range(MAX_CHARACTERISTICS_PER_PRODUCT)]
        row["_characteristics"] = [*extra, (VARIANT_SIZE_CHARACTERISTIC, "", "48")]

        with self.assertRaisesRegex(ValueError, "too many characteristics"):
            validate_rows([row])


if __name__ == "__main__":
    unittest.main()
