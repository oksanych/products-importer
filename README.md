# Product Importer MVP

Local CLI that turns a `modniy-shopping.com.ua` product page into a Prom-compatible XLSX import file.

## Requirements

- Python 3.9+
- Internet access for live product parsing

## Setup

Clone the repository and enter the project root:

```bash
git clone <repo-url>
cd product-importer-mvp
```

Create a local virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

For later runs from a new terminal window, activate the same virtual environment first:

```bash
source .venv/bin/activate
```

## Generate XLSX

Generate an XLSX from a live product page:

```bash
python3 generate_import.py "https://modniy-shopping.com.ua/ua/p3064637917-slitnyj-kupalnik-fuba.html" --color-id 65 --import-price 1000 --position-title "Купальник жіночий чорний" --position-title-ukr "Купальник жіночий чорний"
```

`--color-id` is required and must be exactly two digits. It is added to `Код_товару`.
`--import-price` is required and must be a whole UAH amount. It is written to the Prom `Ціна` column.
`--position-title` and `--position-title-ukr` are required base titles for `Назва_позиції` and `Назва_позиції_укр`; the generator appends each row's UA size.

By default, generated files are saved to:

```text
output/generated-files/
```

The generated file name uses the source product ID:

```text
output/generated-files/import-products-3064637917.xlsx
```

To choose another output directory, pass `--output-dir`:

```bash
python3 generate_import.py "https://modniy-shopping.com.ua/ua/p3064637917-slitnyj-kupalnik-fuba.html" --color-id 65 --import-price 1000 --position-title "Купальник жіночий чорний" --position-title-ukr "Купальник жіночий чорний" --output-dir output/live-test
```

## Local Browser UI

Start the local UI with automatic reload for local development:

```bash
python3 run_ui.py
```

The app opens at:

```text
http://127.0.0.1:8000
```

It accepts a `modniy-shopping.com.ua` product URL, a required 2-digit color ID, a required import price in whole UAH, and required Prom position titles, then downloads the generated Prom XLSX file. UI-generated files are saved in unique run folders under:

```text
output/generated-files/ui-runs/
```

Python, template, and CSS changes are picked up automatically while the UI server is running. Refresh the browser tab if you do not immediately see a template or CSS update.

To start the UI without opening a browser automatically:

```bash
python3 run_ui.py --no-browser
```

To disable automatic reload:

```bash
python3 run_ui.py --no-browser --no-reload
```

To clean local UI-generated XLSX files:

```bash
rm -rf output/generated-files/ui-runs/*
```

These files are generated artifacts and are ignored by git.

## Production Deployment

The app can run as a Render Python Web Service using `render.yaml`.

Production is enabled with:

```text
IMPORTER_ENV=production
```

In production:

- Basic Auth is required for `/` and `/generate`;
- `/healthz` stays public for Render health checks;
- `/docs`, `/redoc`, and `/openapi.json` are disabled;
- generated XLSX files are written under `/tmp/products-importer`;
- each per-request temporary directory is deleted after the download response.

Required Render secret environment variables:

```text
IMPORTER_USERNAME=<admin username>
IMPORTER_PASSWORD=<admin password>
```

These values must be set in Render Dashboard, not committed to git.

Local development keeps auth disabled by default. To test production settings locally:

```bash
IMPORTER_ENV=production \
IMPORTER_USERNAME=admin \
IMPORTER_PASSWORD=secret \
IMPORTER_OUTPUT_ROOT=/tmp/products-importer \
IMPORTER_CLEANUP_DOWNLOADS=true \
python3 -m uvicorn web_app:app --host 127.0.0.1 --port 8000
```

## Fixture Testing

Generate from a local fixture without fetching the live page:

```bash
python3 generate_import.py "https://modniy-shopping.com.ua/ua/p3064637917-slitnyj-kupalnik-fuba.html" --from-html fixtures/modniy_3064637917.html --color-id 65 --import-price 1000 --position-title "Купальник жіночий чорний" --position-title-ukr "Купальник жіночий чорний"
```

Run the test suite:

```bash
python3 -m unittest discover -s tests -v
```

## Troubleshooting

If you see `ModuleNotFoundError: No module named 'lxml'`, activate the virtual environment and reinstall dependencies:

```bash
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

If the UI cannot start because port `8000` is already in use, stop the old local server and start it again:

```bash
lsof -nP -iTCP:8000 -sTCP:LISTEN
kill <PID>
python3 run_ui.py --no-browser
```
