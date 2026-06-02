import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook, load_workbook

from src.prom_contract import (
    GROUP_IDENTIFIER,
    GROUP_NAME,
    GROUP_NAME_UKR,
    GROUP_NUMBER,
    GROUP_SHEET,
    PRODUCT_SHEET,
)
from src.settings import AppSettings, load_settings, validate_template_path


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates" / "export-template.xlsx"


class SettingsTests(unittest.TestCase):
    def test_local_settings_disable_auth_by_default(self):
        settings = load_settings({})

        self.assertFalse(settings.is_production)
        self.assertFalse(settings.auth_enabled)
        self.assertEqual(settings.output_root, Path("output/generated-files/ui-runs"))
        self.assertFalse(settings.cleanup_downloads)

    def test_production_settings_enable_auth_and_cleanup_by_default(self):
        settings = load_settings(
            {
                "IMPORTER_ENV": "production",
                "IMPORTER_USERNAME": "admin",
                "IMPORTER_PASSWORD": "secret",
            }
        )

        self.assertTrue(settings.is_production)
        self.assertTrue(settings.auth_enabled)
        self.assertEqual(settings.output_root, Path("/tmp/products-importer"))
        self.assertTrue(settings.cleanup_downloads)

    def test_production_rejects_disabled_auth(self):
        settings = AppSettings(
            env="production",
            auth_disabled=True,
            username="admin",
            password="secret",
            output_root=Path("/tmp/products-importer"),
            template_path=TEMPLATE,
            cleanup_downloads=True,
        )

        with self.assertRaisesRegex(ValueError, "IMPORTER_AUTH_DISABLED=true"):
            settings.validate()

    def test_production_requires_credentials(self):
        settings = AppSettings(
            env="production",
            auth_disabled=False,
            username=None,
            password="secret",
            output_root=Path("/tmp/products-importer"),
            template_path=TEMPLATE,
            cleanup_downloads=True,
        )

        with self.assertRaisesRegex(ValueError, "IMPORTER_USERNAME and IMPORTER_PASSWORD"):
            settings.validate()

    def test_template_validation_requires_prom_sheets(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            template_path = Path(tmpdir) / "bad-template.xlsx"
            workbook = Workbook()
            workbook.active.title = "Export Products Sheet"
            workbook.save(template_path)
            workbook.close()

            with self.assertRaisesRegex(ValueError, "Export Groups Sheet"):
                validate_template_path(template_path)

    def test_template_validation_requires_128_product_columns(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            template_path = Path(tmpdir) / "bad-template.xlsx"
            workbook = Workbook()
            product_sheet = workbook.active
            product_sheet.title = PRODUCT_SHEET
            product_sheet.append(["Назва_позиції"])
            group_sheet = workbook.create_sheet(GROUP_SHEET)
            group_sheet.append(["Номер_групи", "Назва_групи", "Назва_групи_укр", "Ідентифікатор_групи"])
            group_sheet.append([GROUP_NUMBER, GROUP_NAME, GROUP_NAME_UKR, GROUP_IDENTIFIER])
            workbook.save(template_path)
            workbook.close()

            with self.assertRaisesRegex(ValueError, "128 product columns"):
                validate_template_path(template_path)

    def test_template_validation_requires_expected_single_group_row(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            template_path = Path(tmpdir) / "bad-template.xlsx"
            source = load_workbook(TEMPLATE)
            group_sheet = source[GROUP_SHEET]
            headers = [cell.value for cell in group_sheet[1]]
            group_number_column = headers.index("Номер_групи") + 1
            group_sheet.cell(2, group_number_column).value = 123
            source.save(template_path)
            source.close()

            with self.assertRaisesRegex(ValueError, "31935910 / Купальники"):
                validate_template_path(template_path)


if __name__ == "__main__":
    unittest.main()
