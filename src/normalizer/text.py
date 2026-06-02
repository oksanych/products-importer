from __future__ import annotations

from html import escape
from posixpath import basename
import re
from urllib.parse import urlparse

from src.models.product import Product
from src.normalizer.tags import join_tags
from src.prom_contract import MAX_SEARCH_QUERIES_LENGTH


UK_RU_REPLACEMENTS = {
    "Злитий": "Слитный",
    "злитий": "слитный",
    "Жіночий": "Женский",
    "жіночий": "женский",
    "купальник": "купальник",
    "Танкіні": "Танкини",
    "танкіні": "танкини",
    "плавками": "плавками",
    "коричневий": "коричневый",
    "чорний": "черный",
    "чорний-білий": "черно-белый",
    "синій": "синий",
    "шнурівкою": "шнуровкой",
    "кісточках": "косточках",
    "розмір": "размер",
    "зі": "со",
    "на": "на",
    "сатин": "сатин",
}

COLOR_TRANSLATIONS = {
    "бежевий": "бежевый",
    "білий": "белый",
    "блакитний": "голубой",
    "бордовий": "бордовый",
    "жовтий": "желтый",
    "зелений": "зеленый",
    "кораловий": "коралловый",
    "коричневий": "коричневый",
    "помаранчевий": "оранжевый",
    "рожевий": "розовый",
    "синій": "синий",
    "фіолетовий": "фиолетовый",
    "хакі": "хаки",
    "червоний": "красный",
    "чорний": "черный",
    "чорно-білий": "черно-белый",
}


def base_title(product: Product) -> str:
    title = remove_service_model_code(product.name, product.brand, product.sku)
    title = re.sub(r"(?:\s+\d{2}){2,}\s+розмір\b", "", title, flags=re.I)
    return _collapse(title)


def title_for_size(product: Product, size: str, language: str) -> str:
    title = base_title(product)
    if language == "ru":
        title = translate_uk_to_ru(title)
    return _collapse(f"{title} {size}")


def build_description(product: Product, language: str) -> str:
    title = title_for_size(product, product.size_table[0].ua_size if product.size_table else "", language).strip()
    description = product.description
    if language == "ru":
        title = translate_uk_to_ru(title)
        description = translate_uk_to_ru(description)
    description = remove_service_model_code(description, product.brand, product.sku)
    image_html = _image_html(product.images, title)
    table = _size_table_html(product)
    return "\n".join(
        part
        for part in [
            f"<h2>{_escape_text(title)}</h2>",
            f"<p>{_escape_text(description)}</p>" if description else "",
            image_html,
            table,
        ]
        if part
    )


def search_queries(product: Product, language: str) -> str:
    context = _search_context(product)
    colors_uk = _detect_colors(product)
    has_big_sizes = _has_very_large_size(product) or _has_any(context, "великих розмір", "больших размер", "батал")
    has_split = _has_any(context, "роздільний купальник", "раздельный купальник")
    has_one_piece = _has_any(context, "злитий купальник", "слитный купальник", "суцільний купальник", "сдельный купальник")
    has_tankini = _has_any(context, "танкіні", "танкини")
    has_bikini = _has_any(context, "бікіні", "бикини")
    has_bando = _has_any(context, "бандо")
    has_print = _has_any(context, "принт", "візерунок", "візерунки", "рисунок", "узор")
    has_flowers = _has_any(context, "квіт", "цвет")
    has_straps = _has_any(context, "бретел", "лямк")
    has_push_up = _has_any(context, "пуш ап", "пуш-ап", "push up", "push-up")
    has_underwire = _has_any(context, "кісточк", "косточк")
    has_cup = _has_any(context, "тверда чаш", "твердою чаш", "твердой чаш", "поролонов", "чашк")
    has_high_waist = _has_any(context, "високою посад", "висока талі", "високою талі", "высокая тал", "высокой тал")
    has_pool = _has_any(context, "басейн", "бассейн")

    if language == "ru":
        queries = [
            "купальник женский",
            "женский купальник",
        ]
        if has_pool:
            queries.append("купальник для бассейна")
        if has_split:
            queries.extend(["купальник раздельный", "раздельный купальник"])
        if has_one_piece:
            queries.extend(["слитный купальник", "сдельный купальник"])
        if has_tankini:
            queries.extend(["купальник танкини", "танкини женский"])
        if has_bikini:
            queries.extend(["купальник женский бикини", "бикини"])
        if has_bando:
            queries.extend(["купальник бандо", "бандо"])
        for color_uk in colors_uk:
            color_ru = COLOR_TRANSLATIONS.get(color_uk, translate_uk_to_ru(color_uk)).lower()
            queries.extend([f"купальник {color_ru}", f"{color_ru} купальник"])
        if has_print:
            queries.append("купальник с принтом")
        if has_flowers:
            queries.append("купальник с цветами")
        if has_straps:
            queries.append("купальник с бретелями")
        if has_push_up:
            queries.extend(["купальник пуш ап", "купальник с пуш ап"])
        if has_underwire:
            queries.append("купальник на косточках")
        if has_cup:
            queries.append("купальник с твердой чашкой")
        if has_high_waist:
            queries.extend(["купальник с высокой талией", "купальник высокая талия"])
        if has_big_sizes:
            queries.extend(["купальник больших размеров", "купальник батал"])
            queries.extend(f"купальник {size}" for size in _large_sizes(product))
    else:
        queries = [
            "купальник жіночий",
            "жіночий купальник",
        ]
        if has_pool:
            queries.append("купальник для басейну")
        if has_split:
            queries.extend(["купальник роздільний", "роздільний купальник"])
        if has_one_piece:
            queries.extend(["злитий купальник", "суцільний купальник"])
        if has_tankini:
            queries.extend(["купальник танкіні", "танкіні жіночий"])
        if has_bikini:
            queries.extend(["купальник жіночий бікіні", "бікіні"])
        if has_bando:
            queries.extend(["купальник бандо", "бандо"])
        for color_uk in colors_uk:
            queries.extend([f"купальник {color_uk}", f"{color_uk} купальник"])
        if has_print:
            queries.append("купальник з принтом")
        if has_flowers:
            queries.append("купальник з квітами")
        if has_straps:
            queries.append("купальник з бретелями")
        if has_push_up:
            queries.extend(["купальник з пуш ап", "купальник пуш ап"])
        if has_underwire:
            queries.append("купальник на кісточках")
        if has_cup:
            queries.append("купальник з твердою чашкою")
        if has_high_waist:
            queries.extend(["купальник з високою талією", "купальник висока талія"])
        if has_big_sizes:
            queries.extend(["купальник великих розмірів", "купальник батал"])
            queries.extend(f"купальник {size}" for size in _large_sizes(product))
    return join_tags(_dedupe_and_fit_queries(queries))


def remove_service_model_code(text: str, brand: str, sku: str) -> str:
    result = text or ""
    if brand and sku:
        result = re.sub(rf"\b{re.escape(brand)}\s+{re.escape(sku)}\b", "", result, flags=re.I)
    if sku:
        base_sku = re.sub(r"-\d+$", "", str(sku).strip())
        sku_pattern = rf"{re.escape(base_sku)}(?:-\d+)?"
        result = re.sub(rf"\b[A-ZА-ЯІЇЄҐ][A-Za-zА-Яа-яІіЇїЄєҐґ]+\s+{sku_pattern}\b", "", result)
    return _collapse(result)


def translate_uk_to_ru(text: str) -> str:
    result = text or ""
    for uk, ru in sorted(UK_RU_REPLACEMENTS.items(), key=lambda item: len(item[0]), reverse=True):
        result = re.sub(rf"\b{re.escape(uk)}\b", ru, result)
    return _collapse(result)


def _size_table_html(product: Product) -> str:
    if not product.size_table:
        return ""
    rows = [
        "<table>",
        "<tr><th>Український розмір</th><th>Міжнародний розмір</th><th>На бірці</th><th>Обхват стегон</th><th>Чашка</th></tr>",
    ]
    for item in product.size_table:
        rows.append(
            "<tr>"
            f"<td>{_escape_text(item.ua_size)}</td>"
            f"<td>{_escape_text(item.intl_size or '')}</td>"
            f"<td>{_escape_text(item.label_size or '')}</td>"
            f"<td>{_escape_text(item.hips or '')}</td>"
            f"<td>{_escape_text(item.cup or '')}</td>"
            "</tr>"
        )
    rows.append("</table>")
    return "".join(rows)


def _image_html(images: list[str], title: str) -> str:
    rows = []
    for image in images:
        src = (image or "").strip()
        if not src:
            continue
        alt = basename(urlparse(src).path) or title
        rows.append(
            f'<p style="text-align:center"><img alt="{escape(alt, quote=True)}" '
            f'src="{escape(src, quote=True)}" /></p>'
        )
    return "\n".join(rows)


def _escape_text(value: str) -> str:
    return escape(value or "", quote=True)


def _collapse(value: str) -> str:
    value = re.sub(r"\s+", " ", value or "").strip()
    value = re.sub(r"\s+([,.;:!?])", r"\1", value)
    return value


def _search_context(product: Product) -> str:
    parts = [product.name, product.description]
    parts.extend(product.characteristics.keys())
    parts.extend(product.characteristics.values())
    parts.extend(
        value
        for item in product.size_table
        for value in [item.ua_size, item.intl_size or "", item.label_size or "", item.hips or "", item.cup or ""]
    )
    value = " ".join(part for part in parts if part)
    value = value.casefold().replace("ё", "е").replace("’", "'")
    return _collapse(value)


def _has_any(context: str, *needles: str) -> bool:
    return any(needle.casefold() in context for needle in needles)


def _detect_colors(product: Product) -> list[str]:
    color_text = product.characteristics.get("Колір", "")
    context = _search_context(product)
    detected: list[str] = []
    for color_uk, color_ru in COLOR_TRANSLATIONS.items():
        candidates = {color_uk, color_ru, color_uk.replace("-", " "), color_ru.replace("-", " ")}
        if color_text and any(candidate.casefold() in color_text.casefold() for candidate in candidates):
            detected.append(color_uk.replace("-", " "))
            continue
        if any(candidate.casefold() in context for candidate in candidates):
            detected.append(color_uk.replace("-", " "))
    return list(dict.fromkeys(detected))


def _has_very_large_size(product: Product) -> bool:
    return any(_is_very_large_size(size) for size in _all_size_values(product))


def _large_sizes(product: Product) -> list[str]:
    result: list[str] = []
    for size in _all_size_values(product):
        if _is_large_size(size):
            result.append(size)
    return list(dict.fromkeys(result))[:3]


def _all_size_values(product: Product) -> list[str]:
    return [(item.ua_size or "").strip().upper().replace("Х", "X") for item in product.size_table]


def _is_large_size(size: str) -> bool:
    if re.fullmatch(r"\d{2,3}", size):
        return int(size) >= 50
    return bool(re.fullmatch(r"[2-9]XL|XL", size))


def _is_very_large_size(size: str) -> bool:
    if re.fullmatch(r"\d{2,3}", size):
        return int(size) >= 54
    return bool(re.fullmatch(r"[2-9]XL", size))


def _dedupe_and_fit_queries(queries: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for query in queries:
        value = _collapse(query).lower()
        if not value or value.casefold() in seen:
            continue
        next_result = [*result, value]
        if len(join_tags(next_result)) > MAX_SEARCH_QUERIES_LENGTH:
            break
        seen.add(value.casefold())
        result.append(value)
    return result
