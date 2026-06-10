import tempfile
import unittest
from base64 import b64encode
from pathlib import Path
from typing import Optional
from unittest.mock import patch

from fastapi.testclient import TestClient

import web_app
from src.app_service import GeneratedFile
from src.prom_contract import (
    MAX_SEARCH_QUERIES_LENGTH,
    MAX_SEARCH_QUERY_WORD_LENGTH,
    POSITION_TITLE_INPUT_MAX_LENGTH,
    POSITION_TITLE_UKR_INPUT_MAX_LENGTH,
)
from src.settings import AppSettings

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates" / "export-template.xlsx"
IMPORTER_JS = ROOT / "static" / "importer.js"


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
        self.assertIn("data-tags-input", response.text)
        self.assertIn('data-generate-search-queries-url="/search-queries/generate"', response.text)
        self.assertIn(
            f'name="position_title"\n            type="text"\n            maxlength="{POSITION_TITLE_INPUT_MAX_LENGTH}"',
            response.text,
        )
        self.assertIn(
            f'name="position_title_ukr"\n            type="text"\n            maxlength="{POSITION_TITLE_UKR_INPUT_MAX_LENGTH}"',
            response.text,
        )
        self.assertIn("data-message", response.text)
        self.assertIn(f'data-max-search-queries-length="{MAX_SEARCH_QUERIES_LENGTH}"', response.text)
        self.assertIn(f'data-max-search-query-word-length="{MAX_SEARCH_QUERY_WORD_LENGTH}"', response.text)
        self.assertIn('<script src="http://testserver/static/importer.js" defer></script>', response.text)
        self.assertNotIn("const form = document.querySelector", response.text)
        self.assertIn("Назва позиції (UA)", response.text)
        self.assertIn("Назва позиції (RU)", response.text)
        self.assertLess(response.text.index("Назва позиції (UA)"), response.text.index("Назва позиції (RU)"))
        self.assertIn('placeholder="Купальник жіночий чорний"', response.text)
        self.assertIn('placeholder="Купальник женский черный"', response.text)
        price_input = response.text[
            response.text.index('name="import_price"') : response.text.index(
                "<button", response.text.index('name="import_price"')
            )
        ]
        self.assertNotIn("pattern=", price_input)

    def test_index_renders_tags_input_ui_helpers(self):
        response = self.client.get("/")
        script = IMPORTER_JS.read_text(encoding="utf-8")

        self.assertEqual(response.status_code, 200)
        self.assertIn('class="tags-field"', response.text)
        self.assertIn("Пошукові запити (UA)", response.text)
        self.assertIn("Пошукові запити (RU)", response.text)
        self.assertNotIn("Пошукові запити (Українська)", response.text)
        self.assertNotIn("Пошукові запити (Російська)", response.text)
        self.assertNotIn("Enter или запятая", response.text)
        self.assertGreaterEqual(
            response.text.count(
                f"Enter або кома — додати тег. Максимум {MAX_SEARCH_QUERIES_LENGTH} символи загалом, "
                f"кожне слово до {MAX_SEARCH_QUERY_WORD_LENGTH} символів."
            ),
            2,
        )
        self.assertIn(
            f'class="tags-field__counter" data-tags-counter>0 / {MAX_SEARCH_QUERIES_LENGTH}</span>',
            response.text,
        )
        self.assertIn('data-tags-error-target="search_queries_uk_error"', response.text)
        self.assertIn('data-tags-error-target="search_queries_ru_error"', response.text)
        self.assertIn('id="search_queries_uk_hint"', response.text)
        self.assertIn('id="search_queries_uk_error" data-tags-error hidden', response.text)
        self.assertIn('aria-describedby="search_queries_uk_hint search_queries_uk_error"', response.text)
        self.assertIn('className = "tags-input__tag-text"', script)
        self.assertIn("event.stopPropagation();", script)
        self.assertIn("input.focus();", script)
        self.assertIn(r"replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu", script)
        self.assertIn(
            'setError(`Слово "${longWord}" довше за ${maxSearchQueryWordLength} символів.`);',
            script,
        )
        self.assertIn(
            "setError(`Загальна довжина пошукових запитів перевищує ${maxSearchQueriesLength} символи.`);",
            script,
        )
        self.assertIn('input.addEventListener("input"', script)
        self.assertIn("X-Requested-With", script)
        self.assertIn("clearGeneratedFormFields", script)
        self.assertIn("Згенерувати пошукові запити", response.text)
        self.assertIn("data-generate-search-queries", response.text)
        self.assertIn("replaceExistingSearchQueriesMessage", script)
        self.assertIn("confirm(replaceExistingSearchQueriesMessage)", script)
        self.assertIn('form.addEventListener("set-generated-tags"', script)
        self.assertIn('form.elements.namedItem("product_url").value = ""', script)
        self.assertIn('form.dispatchEvent(new Event("reset-tags"))', script)

    def test_search_queries_generate_endpoint_returns_json(self):
        with patch(
            "web_app.generate_search_queries_for_user_input",
            return_value={
                "search_queries_uk": ["купальник жіночий", "купальник синій"],
                "search_queries_ru": ["купальник женский", "купальник синий"],
            },
        ) as service:
            response = self.client.post(
                "/search-queries/generate",
                data={"product_url": "https://modniy-shopping.com.ua/ua/p3064637917-product.html"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "search_queries_uk": ["купальник жіночий", "купальник синій"],
                "search_queries_ru": ["купальник женский", "купальник синий"],
            },
        )
        service.assert_called_once_with("https://modniy-shopping.com.ua/ua/p3064637917-product.html")

    def test_search_queries_generate_endpoint_returns_wrong_domain_error(self):
        response = self.client.post(
            "/search-queries/generate",
            data={"product_url": "https://example.com/product.html"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"error": "Вставте посилання на товар з modniy-shopping.com.ua."})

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
            output_root=web_app.app.state.settings.output_root,
            template_path=web_app.app.state.settings.template_path,
        )

    def test_healthz_does_not_require_auth_in_production(self):
        client = TestClient(_production_app())

        response = client.get("/healthz")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"ok": True})

    def test_production_routes_require_basic_auth(self):
        client = TestClient(_production_app())

        response = client.get("/")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.headers["www-authenticate"], "Basic")

    def test_production_generate_requires_basic_auth(self):
        client = TestClient(_production_app())

        response = client.post("/generate", data=_valid_generate_form())

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.headers["www-authenticate"], "Basic")

    def test_production_search_queries_generate_requires_basic_auth(self):
        client = TestClient(_production_app())

        response = client.post(
            "/search-queries/generate",
            data={"product_url": "https://modniy-shopping.com.ua/ua/p3064637917-product.html"},
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.headers["www-authenticate"], "Basic")

    def test_valid_basic_auth_allows_production_index(self):
        client = TestClient(_production_app())

        response = client.get("/", headers=_basic_auth_header("admin", "secret"))

        self.assertEqual(response.status_code, 200)
        self.assertIn('name="product_url"', response.text)

    def test_wrong_basic_auth_returns_401(self):
        client = TestClient(_production_app())

        response = client.get("/", headers=_basic_auth_header("admin", "wrong"))

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.headers["www-authenticate"], "Basic")

    def test_docs_are_disabled_in_production(self):
        client = TestClient(_production_app())

        self.assertEqual(client.get("/docs", headers=_basic_auth_header("admin", "secret")).status_code, 404)
        self.assertEqual(client.get("/redoc", headers=_basic_auth_header("admin", "secret")).status_code, 404)
        self.assertEqual(client.get("/openapi.json", headers=_basic_auth_header("admin", "secret")).status_code, 404)

    def test_production_generate_passes_output_root_template_and_preserves_fields(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            output_root = Path(tmpdir) / "render-output"
            app = _production_app(output_root=output_root)
            client = TestClient(app)
            output_path = output_root / "run-id" / "import-products-3064637917.xlsx"
            output_path.parent.mkdir(parents=True)
            output_path.write_bytes(b"xlsx-data")

            with patch(
                "web_app.generate_from_user_input",
                return_value=GeneratedFile(
                    path=output_path,
                    filename=output_path.name,
                    cleanup_dir=output_path.parent,
                ),
            ) as service:
                response = client.post(
                    "/generate",
                    headers=_basic_auth_header("admin", "secret"),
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
        self.assertEqual(response.content, b"xlsx-data")
        service.assert_called_once_with(
            "https://modniy-shopping.com.ua/ua/p3064637917-product.html",
            "65",
            "1000",
            "Купальник жіночий",
            "Купальник жіночий",
            search_queries_uk_raw='["купальник жіночий"]',
            search_queries_ru_raw='["купальник женский"]',
            output_root=output_root,
            template_path=TEMPLATE,
        )

    def test_cleanup_removes_run_directory_after_download_when_enabled(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            output_root = Path(tmpdir) / "render-output"
            run_dir = output_root / "run-id"
            run_dir.mkdir(parents=True)
            output_path = run_dir / "import-products-3064637917.xlsx"
            output_path.write_bytes(b"xlsx-data")
            client = TestClient(_production_app(output_root=output_root, cleanup_downloads=True))

            with patch(
                "web_app.generate_from_user_input",
                return_value=GeneratedFile(
                    path=output_path,
                    filename=output_path.name,
                    cleanup_dir=run_dir,
                ),
            ):
                response = client.post(
                    "/generate",
                    headers=_basic_auth_header("admin", "secret"),
                    data=_valid_generate_form(),
                )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.content, b"xlsx-data")
            self.assertFalse(run_dir.exists())

    def test_cleanup_is_not_attached_when_disabled(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            output_root = Path(tmpdir) / "render-output"
            run_dir = output_root / "run-id"
            run_dir.mkdir(parents=True)
            output_path = run_dir / "import-products-3064637917.xlsx"
            output_path.write_bytes(b"xlsx-data")
            client = TestClient(_production_app(output_root=output_root, cleanup_downloads=False))

            with patch(
                "web_app.generate_from_user_input",
                return_value=GeneratedFile(
                    path=output_path,
                    filename=output_path.name,
                    cleanup_dir=run_dir,
                ),
            ):
                response = client.post(
                    "/generate",
                    headers=_basic_auth_header("admin", "secret"),
                    data=_valid_generate_form(),
                )

            self.assertEqual(response.status_code, 200)
            self.assertTrue(run_dir.exists())

    def test_safe_cleanup_refuses_to_delete_output_root(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            output_root = Path(tmpdir) / "render-output"
            output_root.mkdir()

            with self.assertLogs("web_app", level="WARNING"):
                web_app.safe_cleanup_dir(output_root, output_root)

            self.assertTrue(output_root.exists())

    def test_safe_cleanup_refuses_to_delete_path_outside_output_root(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            output_root = base / "render-output"
            outside_dir = base / "outside"
            output_root.mkdir()
            outside_dir.mkdir()

            with self.assertLogs("web_app", level="WARNING"):
                web_app.safe_cleanup_dir(outside_dir, output_root)

            self.assertTrue(outside_dir.exists())


def _production_app(output_root: Optional[Path] = None, cleanup_downloads: bool = True):
    settings = AppSettings(
        env="production",
        auth_disabled=False,
        username="admin",
        password="secret",
        output_root=output_root or Path("/tmp/products-importer"),
        template_path=TEMPLATE,
        cleanup_downloads=cleanup_downloads,
    )
    return web_app.create_app(settings)


def _basic_auth_header(username: str, password: str) -> dict[str, str]:
    token = b64encode(f"{username}:{password}".encode()).decode("ascii")
    return {"Authorization": f"Basic {token}"}


def _valid_generate_form() -> dict[str, str]:
    return {
        "product_url": "https://modniy-shopping.com.ua/ua/p3064637917-product.html",
        "color_id": "65",
        "import_price": "1000",
        "position_title": "Купальник жіночий",
        "position_title_ukr": "Купальник жіночий",
        "search_queries_uk": "[]",
        "search_queries_ru": "[]",
    }


if __name__ == "__main__":
    unittest.main()
