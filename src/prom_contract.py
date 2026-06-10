from __future__ import annotations

import re

PRODUCT_SHEET = "Export Products Sheet"
GROUP_SHEET = "Export Groups Sheet"
REQUIRED_PROM_SHEETS = {
    PRODUCT_SHEET,
    GROUP_SHEET,
}
PROM_PRODUCT_COLUMN_COUNT = 128

GROUP_NUMBER = 31935910
GROUP_NAME = "Купальники"
GROUP_NAME_UKR = "Купальники"
GROUP_IDENTIFIER = "31935910"
SUBDIVISION_URL = "https://prom.ua/Kupalniki-zhenskie"
SUBDIVISION_ID = "31299"
EXPECTED_GROUP_ROW = {
    "Номер_групи": GROUP_NUMBER,
    "Назва_групи": GROUP_NAME,
    "Назва_групи_укр": GROUP_NAME_UKR,
    "Ідентифікатор_групи": GROUP_IDENTIFIER,
    "Номер_батьківської_групи": None,
    "Ідентифікатор_батьківської_групи": None,
}

VARIANT_SIZE_CHARACTERISTIC = "Розмір жіночого одягу (UA)"

POSITION_TITLE_MAX_LENGTH = 110
POSITION_TITLE_UKR_MAX_LENGTH = 130
POSITION_TITLE_SIZE_SUFFIX_RESERVE = 3
POSITION_TITLE_INPUT_MAX_LENGTH = POSITION_TITLE_MAX_LENGTH - POSITION_TITLE_SIZE_SUFFIX_RESERVE
POSITION_TITLE_UKR_INPUT_MAX_LENGTH = POSITION_TITLE_UKR_MAX_LENGTH - POSITION_TITLE_SIZE_SUFFIX_RESERVE

MAX_SEARCH_QUERIES_LENGTH = 1024
MAX_SEARCH_QUERY_WORD_LENGTH = 50

MAX_CHARACTERISTICS_PER_PRODUCT = 25

PRODUCT_TYPE_RETAIL = "r"
DEFAULT_QUANTITY = "3"
AVAILABILITY_IN_STOCK = "+"
MEASUREMENT_UNIT = "шт."
DEFAULT_CURRENCY = "UAH"

MUST_BE_EMPTY_COLUMNS = (
    "Оптова_ціна",
    "Мінімальне_замовлення_опт",
    "Подарунки",
    "ID_Подарунків",
    "Супутні",
    "ID_Супутніх",
)

# Service codes look like "Brand 12345" or "Brand 12345-6" and must never
# leak into titles, descriptions, or search queries.
SERVICE_CODE_WORD_PATTERN = r"[A-ZА-ЯІЇЄҐ][A-Za-zА-Яа-яІіЇїЄєҐґ]+"
SERVICE_CODE_RE = re.compile(rf"\b{SERVICE_CODE_WORD_PATTERN}\s+\d{{4,}}(?:-\d+)?\b")
