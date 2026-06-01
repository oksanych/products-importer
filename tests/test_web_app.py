import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import web_app
from src.app_service import GeneratedFile


class WebAppTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(web_app.app)

    def test_index_returns_form(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn('name="product_url"', response.text)
        self.assertIn('name="color_id"', response.text)
        self.assertIn('name="import_price"', response.text)
        self.assertIn('name="position_title"', response.text)
        self.assertIn('name="position_title_ukr"', response.text)
        self.assertIn('name="search_queries_uk"', response.text)
        self.assertIn('name="search_queries_ru"', response.text)
        self.assertIn('data-tags-input', response.text)
        self.assertIn('name="position_title"\n            type="text"\n            maxlength="107"', response.text)
        self.assertIn('name="position_title_ukr"\n            type="text"\n            maxlength="127"', response.text)
        self.assertIn("data-message", response.text)
        self.assertIn("X-Requested-With", response.text)
        self.assertIn("clearGeneratedFormFields", response.text)
        self.assertIn('form.elements.namedItem("product_url").value = ""', response.text)
        self.assertIn('form.elements.namedItem("color_id").value = ""', response.text)
        self.assertIn('form.elements.namedItem("import_price").value = ""', response.text)
        self.assertIn('form.elements.namedItem("position_title").value = ""', response.text)
        self.assertIn('form.elements.namedItem("position_title_ukr").value = ""', response.text)
        self.assertIn('form.dispatchEvent(new Event("reset-tags"))', response.text)
        self.assertIn("Назва позиції (UA)", response.text)
        self.assertIn("Назва позиції (RU)", response.text)
        self.assertLess(response.text.index("Назва позиції (UA)"), response.text.index("Назва позиції (RU)"))
        self.assertIn('placeholder="Купальник жіночий чорний"', response.text)
        self.assertIn('placeholder="Купальник женский черный"', response.text)
        price_input = response.text[
            response.text.index('name="import_price"') : response.text.index("<button", response.text.index('name="import_price"'))
        ]
        self.assertNotIn("pattern=", price_input)

    def test_index_renders_tags_input_ui_helpers(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn('class="tags-field"', response.text)
        self.assertIn("Пошукові запити (UA)", response.text)
        self.assertIn("Пошукові запити (RU)", response.text)
        self.assertNotIn("Пошукові запити (Українська)", response.text)
        self.assertNotIn("Пошукові запити (Російська)", response.text)
        self.assertNotIn("Enter или запятая", response.text)
        self.assertGreaterEqual(
            response.text.count("Enter або кома — додати тег. Максимум 1024 символи загалом, кожне слово до 50 символів."),
            2,
        )
        self.assertIn('class="tags-field__counter" data-tags-counter>0 / 1024</span>', response.text)
        self.assertIn('data-tags-error-target="search_queries_uk_error"', response.text)
        self.assertIn('data-tags-error-target="search_queries_ru_error"', response.text)
        self.assertIn('id="search_queries_uk_hint"', response.text)
        self.assertIn('id="search_queries_uk_error" data-tags-error hidden', response.text)
        self.assertIn('aria-describedby="search_queries_uk_hint search_queries_uk_error"', response.text)
        self.assertIn('className = "tags-input__tag-text"', response.text)
        self.assertIn('event.stopPropagation();', response.text)
        self.assertIn('input.focus();', response.text)
        self.assertIn(r"replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu", response.text)
        self.assertIn('setError(`Слово "${longWord}" довше за 50 символів.`);', response.text)
        self.assertIn('setError("Загальна довжина пошукових запитів перевищує 1024 символи.");', response.text)
        self.assertIn('input.addEventListener("input"', response.text)

    def test_invalid_generate_returns_400_with_html_friendly_message(self):
        response = self.client.post(
            "/generate",
            data={
                "product_url": "https://example.com/product.html",
                "color_id": "65",
                "import_price": "1000",
                "position_title": "Купальник жіночий",
                "position_title_ukr": "Купальник жіночий",
                "search_queries_uk": '["купальник жіночий"]',
                "search_queries_ru": '["купальник женский"]',
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("text/html", response.headers["content-type"])
        self.assertIn("Вставте посилання на товар з modniy-shopping.com.ua.", response.text)
        self.assertIn('value="https://example.com/product.html"', response.text)
        self.assertIn('value="65"', response.text)
        self.assertIn('value="1000"', response.text)
        self.assertIn('value="Купальник жіночий"', response.text)
        self.assertIn('value="[&#34;купальник жіночий&#34;]"', response.text)
        self.assertIn('value="[&#34;купальник женский&#34;]"', response.text)

    def test_invalid_fetch_generate_returns_400_json_error(self):
        response = self.client.post(
            "/generate",
            data={
                "product_url": "https://example.com/product.html",
                "color_id": "65",
                "import_price": "1000",
                "position_title": "Купальник жіночий",
                "position_title_ukr": "Купальник жіночий",
            },
            headers={"X-Requested-With": "fetch"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.headers["content-type"], "application/json")
        self.assertEqual(response.json(), {"error": "Вставте посилання на товар з modniy-shopping.com.ua."})

    def test_valid_generate_returns_xlsx_download(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "import-products-3064637917.xlsx"
            output_path.write_bytes(b"xlsx-data")

            with patch(
                "web_app.generate_from_user_input",
                return_value=GeneratedFile(path=output_path, filename=output_path.name),
            ) as service:
                response = self.client.post(
                    "/generate",
                    data={
                        "product_url": "https://modniy-shopping.com.ua/ua/p3064637917-product.html",
                        "color_id": "65",
                        "import_price": "1000",
                        "position_title": "Купальник жіночий",
                        "position_title_ukr": "Купальник жіночий",
                        "search_queries_uk": '["купальник жіночий"]',
                        "search_queries_ru": '["купальник женский"]',
                    },
                )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], web_app.XLSX_MEDIA_TYPE)
        self.assertIn("attachment;", response.headers["content-disposition"])
        self.assertEqual(response.content, b"xlsx-data")
        service.assert_called_once_with(
            "https://modniy-shopping.com.ua/ua/p3064637917-product.html",
            "65",
            "1000",
            "Купальник жіночий",
            "Купальник жіночий",
            search_queries_uk_raw='["купальник жіночий"]',
            search_queries_ru_raw='["купальник женский"]',
        )


if __name__ == "__main__":
    unittest.main()
