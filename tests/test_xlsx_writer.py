import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from openpyxl import load_workbook

from src.prom_contract import PRODUCT_SHEET, VARIANT_SIZE_CHARACTERISTIC
from src.xlsx.writer import write_xlsx_from_template

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates" / "export-template.xlsx"


def base_row(item_id="modniy-1-48", characteristics=None):
    return {
        "_product_id": "1",
        "_characteristics": characteristics
        if characteristics is not None
        else [(VARIANT_SIZE_CHARACTERISTIC, "", "48")],
        "Назва_позиції": "Купальник жіночий 48",
        "Назва_позиції_укр": "Купальник жіночий 48",
        "Ціна": "763",
        "Валюта": "UAH",
        "Посилання_зображення": "https://images.prom.ua/example.jpg",
        "Унікальний_ідентифікатор": "",
        "Ідентифікатор_товару": item_id,
    }


class XlsxWriterTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.output_dir = self._tmp.name

    def write(self, rows, template=TEMPLATE):
        return write_xlsx_from_template(str(template), rows, self.output_dir)

    def test_rejects_empty_rows(self):
        with self.assertRaisesRegex(ValueError, "No rows to write"):
            self.write([])

    def test_output_filename_uses_product_id(self):
        path = self.write([base_row()])

        self.assertEqual(Path(path).name, "import-products-1.xlsx")

    def test_removes_leftover_template_rows(self):
        first = self.write([base_row("modniy-1-48"), base_row("modniy-1-50")])

        second_dir = tempfile.TemporaryDirectory()
        self.addCleanup(second_dir.cleanup)
        second = write_xlsx_from_template(first, [base_row("modniy-1-52")], second_dir.name)

        sheet = load_workbook(second)[PRODUCT_SHEET]
        self.assertEqual(sheet.max_row, 2)

    def test_empty_values_become_none_cells(self):
        path = self.write([base_row()])

        sheet = load_workbook(path)[PRODUCT_SHEET]
        headers = [cell.value for cell in sheet[1]]
        unique_id_column = headers.index("Унікальний_ідентифікатор") + 1
        self.assertIsNone(sheet.cell(row=2, column=unique_id_column).value)

    def test_fills_characteristic_triples_in_consecutive_columns(self):
        characteristics = [("Тип", "", "Купальник"), (VARIANT_SIZE_CHARACTERISTIC, "", "48")]
        path = self.write([base_row(characteristics=characteristics)])

        sheet = load_workbook(path)[PRODUCT_SHEET]
        headers = [cell.value for cell in sheet[1]]
        name_columns = [index + 1 for index, header in enumerate(headers) if header == "Назва_Характеристики"]
        self.assertGreaterEqual(len(name_columns), 2)

        first, second = name_columns[0], name_columns[1]
        self.assertEqual(sheet.cell(row=2, column=first).value, "Тип")
        self.assertIsNone(sheet.cell(row=2, column=first + 1).value)
        self.assertEqual(sheet.cell(row=2, column=first + 2).value, "Купальник")
        self.assertEqual(sheet.cell(row=2, column=second).value, VARIANT_SIZE_CHARACTERISTIC)
        self.assertEqual(sheet.cell(row=2, column=second + 2).value, "48")

    def test_characteristics_beyond_template_columns_are_dropped(self):
        sheet = load_workbook(TEMPLATE)[PRODUCT_SHEET]
        headers = [cell.value for cell in sheet[1]]
        slots = sum(1 for header in headers if header == "Назва_Характеристики")

        characteristics = [(f"Характеристика {index}", "", f"значення {index}") for index in range(slots + 5)]
        path = self.write([base_row(characteristics=characteristics)])

        written = load_workbook(path)[PRODUCT_SHEET]
        written_headers = [cell.value for cell in written[1]]
        name_columns = [index + 1 for index, header in enumerate(written_headers) if header == "Назва_Характеристики"]
        written_names = [written.cell(row=2, column=column).value for column in name_columns]
        self.assertEqual(written_names, [f"Характеристика {index}" for index in range(slots)])


if __name__ == "__main__":
    unittest.main()
