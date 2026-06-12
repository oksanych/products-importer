"""Detects product features (style, shaping, sizes, colors, …) used to
assemble Prom search queries. Code is behavior-locked by the
characterization tests in tests/test_search_keywords_characterization.py."""

from __future__ import annotations

import re
from dataclasses import dataclass

from src.models.product import Product
from src.normalizer._text_utils import collapse_text as _collapse
from src.normalizer.search_lexicon import COLOR_TRANSLATIONS, NEGATIVE_VALUES

_NUMERIC_SIZE_RE = re.compile(r"\d{2,3}")
_LARGE_INTL_SIZE_RE = re.compile(r"(?:[2-9]XL|XXL|XXXL)")
_CANDIDATE_INTL_SIZE_RE = re.compile(r"(?:[2-9]XL|XL|XXL|XXXL)")
_STRONG_PLUS_INTL_SIZE_RE = re.compile(r"(?:[4-9]XL)")
_XL_SORT_RE = re.compile(r"([2-9])XL")
_LARGE_CUP_RE = re.compile(r"[D-FGЕЄ]")


@dataclass(frozen=True)
class ProductFacts:
    context: str
    colors_uk: list[str]
    large_sizes: list[str]
    has_big_sizes: bool
    allow_full_wording: bool
    has_split: bool
    has_one_piece: bool
    has_shorts: bool
    has_top: bool
    has_mayka: bool
    has_tankini: bool
    has_swim_dress: bool
    has_shaping: bool
    has_tummy_shaping: bool
    has_high_waist: bool
    has_bikini: bool
    has_bando: bool
    has_print: bool
    has_flowers: bool
    has_straps: bool
    has_push_up: bool
    has_underwire: bool
    has_cup: bool
    has_hard_cup: bool
    has_big_bust: bool
    has_pool: bool


def detect_facts(product: Product) -> ProductFacts:
    context = _search_context(product)
    large_sizes = _large_sizes(product)
    has_push_up = _has_confirmed_feature(
        product,
        context,
        characteristic_needles=("пуш", "push"),
        positive=("пуш ап", "пуш-ап", "пушап", "push up", "push-up"),
        negative=("без пуш", "пуш-ап немає", "пуш ап немає", "пуш-ап нет", "пуш ап нет", "push-up no", "push up no"),
    )
    has_big_sizes = _has_plus_size(product) or _has_any(
        context,
        "великих розмір",
        "великий розмір",
        "больших размер",
        "большой размер",
        "батал",
        "plus size",
    )
    strong_plus = _has_strong_plus_size(product) or _has_any(context, "для повн", "для полн", "повних", "полных")
    has_underwire = _has_positive_feature(
        context,
        positive=("кісточк", "косточк"),
        negative=("без кісточ", "без косточ"),
    )
    has_hard_cup = _has_any(context, "тверда чаш", "твердою чаш", "твердой чаш", "формован", "поролон")
    has_cup = has_hard_cup or _has_any(context, "м'як", "м’якою чаш", "м'якими чаш", "м’якими чаш", "чашеч", "чашк")
    has_big_bust = _has_large_cup(product) or _has_any(
        context, "великі груди", "великі груді", "большую груд", "большая груд"
    )
    return ProductFacts(
        context=context,
        colors_uk=_detect_colors(product, context),
        large_sizes=large_sizes,
        has_big_sizes=has_big_sizes,
        allow_full_wording=has_big_sizes and strong_plus,
        has_split=_has_any(
            context,
            "роздільний купальник",
            "купальник роздільний",
            "раздельный купальник",
            "купальник раздельный",
        ),
        has_one_piece=_has_one_piece(context),
        has_shorts=_has_any(context, "шорт"),
        has_top=_has_any(context, "топ"),
        has_mayka=_has_any(context, "майк"),
        has_tankini=_has_any(context, "танкіні", "танкини"),
        has_swim_dress=_has_any(
            context,
            "купальник плаття",
            "купальник-плаття",
            "купальник сукня",
            "купальник-сукня",
            "купальник платье",
            "купальник-платье",
            "свім-дрес",
            "swim dress",
        ),
        has_shaping=_has_positive_feature(
            context,
            positive=("утяж", "стяг", "корекц", "коррекц", "tummy control"),
            negative=("без утяж", "без стяг", "без корекц", "без коррекц"),
        ),
        has_tummy_shaping=_has_positive_feature(
            context,
            positive=(
                "утяжка живота",
                "утяжкою живота",
                "утяжкой живота",
                "стягує живіт",
                "стягування живота",
                "корекція живота",
                "коррекция живота",
                "tummy control",
            ),
            negative=("без утяж", "без стяг", "без корекц", "без коррекц"),
        ),
        has_high_waist=_has_any(
            context,
            "високою посад",
            "висока посад",
            "високою талі",
            "висока талі",
            "високими трус",
            "высокой посад",
            "высокая посад",
            "высокой тал",
            "высокая тал",
            "высокими трус",
            "завышенн",
        ),
        has_bikini=_has_any(context, "бікіні", "бикини"),
        has_bando=_has_any(context, "бандо"),
        has_print=_has_any(context, "принт", "візерунок", "візерунки", "рисунок", "узор"),
        has_flowers=_has_any(context, "квіт", "цвет"),
        has_straps=_has_any(context, "бретел", "лямк"),
        has_push_up=has_push_up,
        has_underwire=has_underwire,
        has_cup=has_cup,
        has_hard_cup=has_hard_cup,
        has_big_bust=has_big_bust,
        has_pool=_has_any(context, "басейн", "бассейн"),
    )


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


def _has_positive_feature(context: str, *, positive: tuple[str, ...], negative: tuple[str, ...]) -> bool:
    return not _has_any(context, *negative) and _has_any(context, *positive)


def _has_confirmed_feature(
    product: Product,
    context: str,
    *,
    characteristic_needles: tuple[str, ...],
    positive: tuple[str, ...],
    negative: tuple[str, ...],
) -> bool:
    if _has_negative_characteristic_value(product, *characteristic_needles):
        return False
    return _has_positive_feature(context, positive=positive, negative=negative)


def _has_negative_characteristic_value(product: Product, *key_needles: str) -> bool:
    for key, value in product.characteristics.items():
        key_value = key.casefold().replace("ё", "е")
        if not any(needle.casefold() in key_value for needle in key_needles):
            continue
        if _is_negative_value(value):
            return True
    return False


def _is_negative_value(value: str) -> bool:
    normalized = _collapse(value).casefold().replace("ё", "е")
    return normalized in NEGATIVE_VALUES


def _has_one_piece(context: str) -> bool:
    return _has_any(
        context,
        "злитий купальник",
        "купальник злитий",
        "суцільний купальник",
        "купальник суцільний",
        "цільний купальник",
        "купальник цільний",
        "закритий купальник",
        "слитный купальник",
        "купальник слитный",
        "сдельный купальник",
        "купальник сдельный",
        "цельный купальник",
        "купальник цельный",
        "закрытый купальник",
    )


def _detect_colors(product: Product, context: str) -> list[str]:
    color_text = product.characteristics.get("Колір", "")
    detected: list[str] = []
    for color_uk, color_ru in COLOR_TRANSLATIONS.items():
        candidates = {color_uk, color_ru, color_uk.replace("-", " "), color_ru.replace("-", " ")}
        if color_text and any(candidate.casefold() in color_text.casefold() for candidate in candidates):
            detected.append(color_uk.replace("-", " "))
            continue
        if any(candidate.casefold() in context for candidate in candidates):
            detected.append(color_uk.replace("-", " "))
    return list(dict.fromkeys(detected))


def _large_sizes(product: Product) -> list[str]:
    result: list[str] = []
    for size in _all_size_values(product):
        if _is_size_query_candidate(size):
            result.append(size)
    return sorted(dict.fromkeys(result), key=_size_sort_key, reverse=True)[:3]


def _has_plus_size(product: Product) -> bool:
    return any(_is_large_size(size) for size in _all_size_values(product))


def _has_strong_plus_size(product: Product) -> bool:
    return any(_is_strong_plus_size(size) for size in _all_size_values(product))


def _all_size_values(product: Product) -> list[str]:
    result: list[str] = []
    for item in product.size_table:
        for value in [item.ua_size, item.intl_size or "", item.label_size or ""]:
            normalized = (value or "").strip().upper().replace("Х", "X")
            if normalized:
                result.append(normalized)
    return result


def _is_large_size(size: str) -> bool:
    if _NUMERIC_SIZE_RE.fullmatch(size):
        return int(size) >= 54
    return bool(_LARGE_INTL_SIZE_RE.fullmatch(size))


def _is_size_query_candidate(size: str) -> bool:
    if _NUMERIC_SIZE_RE.fullmatch(size):
        return int(size) >= 50
    return bool(_CANDIDATE_INTL_SIZE_RE.fullmatch(size))


def _is_strong_plus_size(size: str) -> bool:
    if _NUMERIC_SIZE_RE.fullmatch(size):
        return int(size) >= 56
    return bool(_STRONG_PLUS_INTL_SIZE_RE.fullmatch(size))


def _size_sort_key(size: str) -> int:
    if _NUMERIC_SIZE_RE.fullmatch(size):
        return int(size)
    match = _XL_SORT_RE.fullmatch(size)
    if match:
        return 100 + int(match.group(1))
    if size == "XXL":
        return 102
    if size == "XXXL":
        return 103
    return 0


def _has_large_cup(product: Product) -> bool:
    values = " ".join((item.cup or "").upper() for item in product.size_table)
    return bool(_LARGE_CUP_RE.search(values))
