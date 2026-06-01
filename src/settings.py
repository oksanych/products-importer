from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

from openpyxl import load_workbook

from src.prom_contract import (
    EXPECTED_GROUP_ROW,
    GROUP_NAME,
    GROUP_NUMBER,
    GROUP_SHEET,
    PRODUCT_SHEET,
    PROM_PRODUCT_COLUMN_COUNT,
    REQUIRED_PROM_SHEETS,
)

DEFAULT_TEMPLATE_PATH = Path("templates/export-template.xlsx")
DEFAULT_LOCAL_OUTPUT_ROOT = Path("output/generated-files/ui-runs")
DEFAULT_PRODUCTION_OUTPUT_ROOT = Path("/tmp/products-importer")


@dataclass(frozen=True)
class AppSettings:
    env: str
    auth_disabled: bool
    username: str | None
    password: str | None
    output_root: Path
    template_path: Path
    cleanup_downloads: bool

    @property
    def is_production(self) -> bool:
        return self.env == "production"

    @property
    def auth_enabled(self) -> bool:
        return not self.auth_disabled

    def validate(self) -> None:
        if self.is_production and self.auth_disabled:
            raise ValueError("IMPORTER_AUTH_DISABLED=true is not allowed in production")

        if self.is_production and self.auth_enabled:
            if not self.username or not self.password:
                raise ValueError("IMPORTER_USERNAME and IMPORTER_PASSWORD are required in production")

        validate_template_path(self.template_path)


def load_settings(environ: Mapping[str, str] | None = None) -> AppSettings:
    source = os.environ if environ is None else environ
    env = _env_string(source, "IMPORTER_ENV", "development").lower()
    is_production = env == "production"

    return AppSettings(
        env=env,
        auth_disabled=_env_bool(
            source,
            "IMPORTER_AUTH_DISABLED",
            default=not is_production,
        ),
        username=_optional_env_string(source, "IMPORTER_USERNAME"),
        password=_optional_env_string(source, "IMPORTER_PASSWORD"),
        output_root=Path(
            _env_string(
                source,
                "IMPORTER_OUTPUT_ROOT",
                str(DEFAULT_PRODUCTION_OUTPUT_ROOT if is_production else DEFAULT_LOCAL_OUTPUT_ROOT),
            )
        ),
        template_path=Path(_env_string(source, "IMPORTER_TEMPLATE_PATH", str(DEFAULT_TEMPLATE_PATH))),
        cleanup_downloads=_env_bool(
            source,
            "IMPORTER_CLEANUP_DOWNLOADS",
            default=is_production,
        ),
    )


def validate_template_path(template_path: Path) -> None:
    if not template_path.exists():
        raise ValueError(f"Template file does not exist: {template_path}")

    workbook = load_workbook(template_path, read_only=True)
    try:
        missing_sheets = REQUIRED_PROM_SHEETS - set(workbook.sheetnames)
        if missing_sheets:
            raise ValueError(
                f"Template file is missing required Prom.ua sheets: {sorted(missing_sheets)}"
            )
        _validate_product_sheet(workbook[PRODUCT_SHEET])
        _validate_group_sheet(workbook[GROUP_SHEET])
    finally:
        workbook.close()


def _validate_product_sheet(sheet) -> None:
    headers = [cell.value for cell in sheet[1]]
    if len(headers) != PROM_PRODUCT_COLUMN_COUNT:
        raise ValueError(
            f"Template Export Products Sheet must contain {PROM_PRODUCT_COLUMN_COUNT} product columns"
        )
    if sheet.max_row != 1:
        raise ValueError("Template Export Products Sheet must contain only the header row")


def _validate_group_sheet(sheet) -> None:
    if sheet.max_row != 2:
        raise ValueError(
            f"Template Export Groups Sheet must keep only {GROUP_NUMBER} / {GROUP_NAME}"
        )

    headers = [cell.value for cell in sheet[1]]
    header_to_index = {header: index + 1 for index, header in enumerate(headers) if header}
    missing_headers = [header for header in EXPECTED_GROUP_ROW if header not in header_to_index]
    if missing_headers:
        raise ValueError(
            f"Template Export Groups Sheet is missing expected group columns: {missing_headers}"
        )

    actual_group = {
        header: sheet.cell(2, header_to_index[header]).value
        for header in EXPECTED_GROUP_ROW
    }
    if actual_group != EXPECTED_GROUP_ROW:
        raise ValueError(
            f"Template Export Groups Sheet must keep only {GROUP_NUMBER} / {GROUP_NAME}"
        )


def _env_string(source: Mapping[str, str], key: str, default: str) -> str:
    value = source.get(key)
    if value is None or not value.strip():
        return default
    return value.strip()


def _optional_env_string(source: Mapping[str, str], key: str) -> str | None:
    value = source.get(key)
    if value is None or not value.strip():
        return None
    return value.strip()


def _env_bool(source: Mapping[str, str], key: str, *, default: bool) -> bool:
    value = source.get(key)
    if value is None or not value.strip():
        return default

    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"{key} must be true or false")
