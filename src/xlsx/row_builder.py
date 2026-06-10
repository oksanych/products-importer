from __future__ import annotations

import logging
import zlib

from src.models.product import Product, SizeVariant
from src.normalizer.sku import format_product_code
from src.normalizer.tags import join_tags
from src.normalizer.text import build_description, search_queries
from src.normalizer.title import position_title_for_size, position_title_ukr_for_size
from src.prom_contract import (
    AVAILABILITY_IN_STOCK,
    DEFAULT_CURRENCY,
    DEFAULT_QUANTITY,
    GROUP_IDENTIFIER,
    GROUP_NAME,
    GROUP_NUMBER,
    MAX_CHARACTERISTICS_PER_PRODUCT,
    MEASUREMENT_UNIT,
    PRODUCT_TYPE_RETAIL,
    SUBDIVISION_ID,
    SUBDIVISION_URL,
    VARIANT_SIZE_CHARACTERISTIC,
)
from src.xlsx.types import Characteristic, XlsxRow

logger = logging.getLogger(__name__)


def numeric_crc32_group_id(product_id: str) -> int:
    return (zlib.crc32(product_id.encode("ascii")) % 900_000_000) + 1


def build_xlsx_rows(
    product: Product,
    *,
    color_id: str,
    position_title: str,
    position_title_ukr: str,
    price_override: int | None = None,
    search_queries_uk: list[str] | None = None,
    search_queries_ru: list[str] | None = None,
) -> list[XlsxRow]:
    rows: list[XlsxRow] = []
    group_id = numeric_crc32_group_id(product.product_id)
    images = ", ".join(product.images)
    description_uk = build_description(product, "uk")
    description_ru = build_description(product, "ru")
    product_code = format_product_code(product.sku, color_id)
    price = price_override if price_override is not None else product.price
    search_queries_ru_value = (
        join_tags(search_queries_ru) if search_queries_ru is not None else search_queries(product, "ru")
    )
    search_queries_uk_value = (
        join_tags(search_queries_uk) if search_queries_uk is not None else search_queries(product, "uk")
    )

    for size in product.size_table:
        row: XlsxRow = {
            "_product_id": product.product_id,
            "_characteristics": build_characteristics(product, size),
            "Код_товару": product_code,
            "Назва_позиції": position_title_for_size(position_title, size.ua_size),
            "Назва_позиції_укр": position_title_ukr_for_size(position_title_ukr, size.ua_size),
            "Пошукові_запити": search_queries_ru_value,
            "Пошукові_запити_укр": search_queries_uk_value,
            "Опис": description_ru,
            "Опис_укр": description_uk,
            "Тип_товару": PRODUCT_TYPE_RETAIL,
            "Ціна": price,
            "Валюта": product.currency or DEFAULT_CURRENCY,
            "Одиниця_виміру": MEASUREMENT_UNIT,
            "Мінімальний_обсяг_замовлення": "",
            "Оптова_ціна": "",
            "Мінімальне_замовлення_опт": "",
            "Посилання_зображення": images,
            "Наявність": AVAILABILITY_IN_STOCK,
            "Кількість": DEFAULT_QUANTITY,
            "Номер_групи": GROUP_NUMBER,
            "Назва_групи": GROUP_NAME,
            "Посилання_підрозділу": SUBDIVISION_URL,
            "Можливість_поставки": "",
            "Термін_поставки": "",
            "Спосіб_пакування": "",
            "Спосіб_пакування_укр": "",
            "Унікальний_ідентифікатор": "",
            "Ідентифікатор_товару": f"modniy-{product.product_id}-{size.ua_size}",
            "Ідентифікатор_підрозділу": SUBDIVISION_ID,
            "Ідентифікатор_групи": GROUP_IDENTIFIER,
            "Виробник": product.brand,
            "Країна_виробник": product.characteristics.get("Країна виробник", ""),
            "Знижка": "",
            "ID_групи_різновидів": group_id,
            "Особисті_нотатки": "",
            "Продукт_на_сайті": product.url,
            "Термін_дії_знижки_від": "",
            "Термін_дії_знижки_до": "",
            "Ціна_від": "-",
            "Ярлик": "",
            "HTML_заголовок": "",
            "HTML_заголовок_укр": "",
            "HTML_опис": "",
            "HTML_опис_укр": "",
            "Подарунки": "",
            "Супутні": "",
            "ID_Подарунків": "",
            "ID_Супутніх": "",
            "Код_маркування_(GTIN)": "",
            "Номер_пристрою_(MPN)": "",
            "Вага,кг": "",
            "Ширина,см": "",
            "Висота,см": "",
            "Довжина,см": "",
            "Де_знаходиться_товар": "",
        }
        rows.append(row)
    return rows


def build_characteristics(product: Product, size: SizeVariant) -> list[Characteristic]:
    names = [
        "Тип",
        "Колір",
        "Склад",
        "Тип трусів",
        "Тип тканини",
        "Тип роздільного купальника",
        "Тип злитного купальника",
        "Візерунки і принти",
        "Тип бюстгальтера",
        "Стан",
        "Виробник",
        "Країна виробник",
    ]
    characteristics: list[Characteristic] = []
    for name in names:
        value = product.characteristics.get(name)
        if value:
            characteristics.append((name, "", value))
    characteristics.append((VARIANT_SIZE_CHARACTERISTIC, "", size.ua_size))
    if len(characteristics) > MAX_CHARACTERISTICS_PER_PRODUCT:
        logger.warning(
            "Product %s: dropping %d characteristics over the limit of %d",
            product.product_id,
            len(characteristics) - MAX_CHARACTERISTICS_PER_PRODUCT,
            MAX_CHARACTERISTICS_PER_PRODUCT,
        )
    return characteristics[:MAX_CHARACTERISTICS_PER_PRODUCT]
