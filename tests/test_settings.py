import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook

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


if __name__ == "__main__":
    unittest.main()
