# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Run all tests
python3 -m unittest discover -s tests -v

# Run a single test file
python3 -m unittest tests.test_parser -v

# Lint, format check, type check (dev tools install via `uv sync`)
ruff check .
ruff format --check .
mypy

# Start the local UI (auto-reload on *.py, *.html, *.css — NOT *.js, hard-refresh for JS changes)
python3 run_ui.py

# Start without auto-open
python3 run_ui.py --no-browser

# CLI: generate from live URL
python3 generate_import.py "<product-url>" --color-id 65 --import-price 1000 \
  --position-title "Купальник жіночий чорний" \
  --position-title-ukr "Купальник жіночий чорний"

# CLI: generate from local fixture (no network)
python3 generate_import.py "<product-url>" --from-html fixtures/modniy_3064637917.html \
  --color-id 65 --import-price 1000 \
  --position-title "Купальник жіночий чорний" \
  --position-title-ukr "Купальник жіночий чорний"

# Install dependencies (preferred)
uv sync
# or via pip
python3 -m pip install -r requirements.txt
```

After XLSX-related changes, manually verify the generated file:
- product sheet has exactly 128 columns
- group sheet has only `31935910 / Купальники`
- rows have empty `Унікальний_ідентифікатор`
- `ID_групи_різновидів` is numeric and shared across all size rows

## Architecture

The pipeline has four layers:

**1. Parser** (`src/parser/modniy_shopping.py`)
Fetches HTML from `modniy-shopping.com.ua` and extracts a `Product` dataclass (`src/models/product.py`). Parsing reads JSON-LD `Product` structured data for name/SKU/brand/price, then falls back to DOM scraping for characteristics, images, and the size table. Size tables may be horizontal or vertical; a third fallback extracts sizes from the product title.

**2. Core pipeline** (`src/main.py`)
`generate_import_file` / `generate_import_file_from_html` orchestrate the three steps: parse → build rows → validate → write. This is the entry point for both the CLI and the web app.

**3. Row builder** (`src/xlsx/row_builder.py`)
`build_xlsx_rows` turns a `Product` into a list of `XlsxRow` dicts (one per size). Keys are Prom XLSX column names (Cyrillic). `ID_групи_різновидів` is a CRC32 hash of the product ID. `_product_id` and `_characteristics` are internal keys stripped by the writer.

**4. Writer** (`src/xlsx/writer.py`)
Copies `templates/export-template.xlsx`, writes product rows into `Export Products Sheet`, and saves to the output directory. The template must always contain exactly one header row in the product sheet and exactly the single `31935910 / Купальники` group row.

**Web app** (`web_app.py`)
FastAPI app created by `create_app()`. The `/generate` endpoint delegates to `app_service.generate_from_user_input`, which validates inputs and calls the core pipeline. In production (`IMPORTER_ENV=production`), Basic Auth is enforced and `/docs` is hidden. Settings are loaded from environment variables via `src/settings.py`.

**App service** (`src/app_service.py`)
Validation bridge between raw form inputs and the core pipeline. Raises `InputValidationError` or `GenerationError` (both `AppServiceError`) with Ukrainian user-facing messages.

## Key Contracts

All Prom column constraints live in `src/prom_contract.py` — import from there rather than hardcoding:
- `POSITION_TITLE_MAX_LENGTH = 110`, `POSITION_TITLE_UKR_MAX_LENGTH = 130` (including the size suffix)
- `MAX_SEARCH_QUERIES_LENGTH = 1024`, `MAX_SEARCH_QUERY_WORD_LENGTH = 50`
- `PROM_PRODUCT_COLUMN_COUNT = 128`
- `VARIANT_SIZE_CHARACTERISTIC = "Розмір жіночого одягу (UA)"` — the only allowed variant axis
- `MAX_CHARACTERISTICS_PER_PRODUCT = 25`
- Row value defaults: `PRODUCT_TYPE_RETAIL`, `DEFAULT_QUANTITY`, `AVAILABILITY_IN_STOCK`, `MEASUREMENT_UNIT`, `DEFAULT_CURRENCY`
- `MUST_BE_EMPTY_COLUMNS` — columns that must stay empty in every row
- `SERVICE_CODE_RE` / `SERVICE_CODE_WORD_PATTERN` — service-code detection shared by validator and text normalizer

`Код_товару` format: `MS` + SKU with trailing `-digits` removed + 2-digit color ID (e.g. `MSsomesku65`). Enforced in `src/normalizer/sku.py`.

`Ідентифікатор_товару` format: `modniy-{product_id}-{ua_size}` — do not change without checking Prom documentation.

`Унікальний_ідентифікатор` must stay empty for new products.

## Environment Variables

| Variable | Default | Notes |
|---|---|---|
| `IMPORTER_ENV` | `development` | Set to `production` to enable auth |
| `IMPORTER_AUTH_DISABLED` | `true` in dev, `false` in prod | Cannot be `true` in production |
| `IMPORTER_USERNAME` / `IMPORTER_PASSWORD` | — | Required in production |
| `IMPORTER_OUTPUT_ROOT` | `output/generated-files/ui-runs` (dev) / `/tmp/products-importer` (prod) | |
| `IMPORTER_TEMPLATE_PATH` | `templates/export-template.xlsx` | |
| `IMPORTER_CLEANUP_DOWNLOADS` | `false` (dev) / `true` (prod) | Deletes per-request dir after download |

## Important Rules

- `--color-id` must be exactly two digits.
- `--import-price` must be a whole UAH integer.
- `--position-title` and `--position-title-ukr` are required.
- `templates/export-template.xlsx` must stay clean: product sheet = header only, group sheet = header + single Купальники row. Do not add or remove rows.
- Do not commit `.venv/`, `output/`, `__pycache__`, `.DS_Store`, or generated XLSX files.
- `IMPORTER_AUTH_DISABLED=true` is rejected at startup when `IMPORTER_ENV=production`.
- `/healthz` must stay unauthenticated.
- `AGENTS.md` duplicates these rules for other AI tools — when changing a rule here, update it there too.
- Python is pinned to 3.12 via `.python-version` for uv, but code must stay compatible with 3.9+ (`pyproject.toml` floor).
- Merging to `main` auto-deploys to Render production (`autoDeployTrigger: checksPass` in `render.yaml`).

## Search Queries

Search queries (`Пошукові_запити` / `Пошукові_запити_укр`) can be provided manually or auto-generated.

**Auto-generation endpoint:** `POST /search-queries/generate` (form field: `product_url`). Returns `{"search_queries_uk": [...], "search_queries_ru": [...]}`. The UI calls this to pre-populate the tag inputs.

**Engine:** spans three modules. `src/normalizer/product_facts.py` detects product features into a `ProductFacts` dataclass (one-piece/split style, push-up, underwire, high-waist, shaping, colors, plus-size, etc.) by scanning name, description, and characteristics. `src/normalizer/search_lexicon.py` holds the language data (color translations, noise-word regex, negative values). `src/normalizer/search_keywords.py` assembles Prom-targeted phrases in both Ukrainian and Russian; queries are de-duped and greedily trimmed to fit `MAX_SEARCH_QUERIES_LENGTH`. Query order is part of the output contract — it is locked byte-for-byte by `tests/test_search_keywords_characterization.py`.

**Wire format:** The `search_queries_uk` / `search_queries_ru` form fields carry a **JSON array string** (e.g. `["купальник жіночий", "суцільний купальник"]`). Parsed by `src/normalizer/tags.py:parse_tags_json`. This applies to both form submissions and test fixtures.

## Fixtures

HTML snapshots in `fixtures/` allow offline testing without network access. Use `--from-html` in the CLI or pass `html` directly to `generate_import_file_from_html` in tests. The fixture product IDs are embedded in the filenames.
