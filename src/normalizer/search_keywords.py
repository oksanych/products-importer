from __future__ import annotations

import re
from dataclasses import dataclass

from src.models.product import Product
from src.normalizer._text_utils import collapse_text as _collapse
from src.normalizer.tags import join_tags
from src.prom_contract import MAX_SEARCH_QUERIES_LENGTH, MAX_SEARCH_QUERY_WORD_LENGTH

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

NOISE_RE = re.compile(
    r"\b("
    r"купити|купить|замовити|заказать|ціна|цена|недорого|скидки|знижки|розпродаж|распродажа|"
    r"київ|киев|україна|украина|дроп|дропшипінг|дропшиппинг|опт|гуртом|постачальник|поставщик|"
    r"шафа|розетка|олх|olx|модна каста|lascana|джинси|джинсы|"
    r"мужской|мужские|чоловічі|чоловічий|детские|дитячі|дитячий|для девочки|для мальчика|"
    r"для вагітних|для беременных|здельный|відрядний|роздельный|купальникк|купальниу|купалтники|купальніки"
    r")\b",
    re.I,
)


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


def search_queries(product: Product, language: str) -> str:
    facts = _detect_facts(product)
    queries = _queries_for_language(facts, "ru" if language == "ru" else "uk")
    return join_tags(_dedupe_and_fit_queries(queries))


def _detect_facts(product: Product) -> ProductFacts:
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


def _queries_for_language(facts: ProductFacts, language: str) -> list[str]:
    queries: list[str] = []
    if language == "ru":
        _add_ru_cluster_queries(queries, facts)
        queries.extend(["купальник женский", "женский купальник", "купальники женские", "женский купальный костюм"])
        if facts.has_pool:
            queries.append("купальник для бассейна")
        if facts.has_print:
            queries.append("купальник с принтом")
        if facts.has_flowers:
            queries.append("купальник с цветами")
        if facts.has_straps:
            queries.append("купальник с бретелями")
        if facts.has_hard_cup:
            queries.append("купальник с твердой чашкой")
        if facts.has_cup:
            queries.append("купальник с чашками")
        _add_ru_plus_size_queries(queries, facts)
        _add_ru_color_queries(queries, facts)
        if facts.has_big_sizes:
            queries.extend(f"купальник {size}" for size in facts.large_sizes[:3])
    else:
        _add_uk_cluster_queries(queries, facts)
        queries.extend(["купальник жіночий", "жіночий купальник", "купальники жіночі", "жіночий купальний костюм"])
        if facts.has_pool:
            queries.append("купальник для басейну")
        if facts.has_print:
            queries.append("купальник з принтом")
        if facts.has_flowers:
            queries.append("купальник з квітами")
        if facts.has_straps:
            queries.append("купальник з бретелями")
        if facts.has_hard_cup:
            queries.append("купальник з твердою чашкою")
        if facts.has_cup:
            queries.append("купальник з чашечками")
        _add_uk_plus_size_queries(queries, facts)
        _add_uk_color_queries(queries, facts)
        if facts.has_big_sizes:
            queries.extend(f"купальник {size}" for size in facts.large_sizes[:3])
    return queries


def _add_uk_cluster_queries(queries: list[str], facts: ProductFacts) -> None:
    if facts.has_shorts:
        queries.extend(["купальник з шортами", "жіночий купальник з шортами", "купальники з шортами"])
        if facts.has_top:
            queries.extend(["купальник шорти і топ", "купальник з топом і шортами"])
        queries.append("купальник з шортиками")
        if facts.has_split:
            queries.append("роздільний купальник з шортами")
        if facts.has_big_sizes:
            queries.append("купальник з шортами великих розмірів")
    if facts.has_shaping:
        queries.extend(["купальник з утяжкою", "стягуючий купальник", "утягуючий купальник"])
        if facts.has_one_piece:
            queries.append("суцільний купальник з утяжкою")
        if facts.has_tummy_shaping:
            queries.append("купальник з утяжкою живота")
            if facts.has_one_piece:
                queries.append("суцільний купальник з утяжкою живота")
    if facts.has_high_waist:
        queries.extend(
            [
                "купальник з високою талією",
                "купальник з високою посадкою",
                "купальник жіночий з високою посадкою",
                "купальник з високими трусиками",
            ]
        )
        if facts.has_split:
            queries.append("роздільний купальник з високою посадкою")
    if facts.has_swim_dress:
        queries.extend(["купальник плаття", "купальник-плаття", "купальник сукня", "плаття купальник"])
        if facts.has_big_sizes:
            queries.extend(["купальник плаття великих розмірів", "купальник сукня великих розмірів"])
    if facts.has_tankini:
        queries.extend(["купальник танкіні", "танкіні жіночий"])
        if facts.has_shorts:
            queries.append("купальник танкіні з шортами")
    if facts.has_mayka:
        queries.append("купальник з майкою")
    if facts.has_one_piece:
        queries.extend(
            [
                "суцільний купальник",
                "злитий купальник",
                "закритий купальник",
                "купальник жіночий суцільний",
                "жіночий суцільний купальник",
            ]
        )
    if facts.has_split:
        queries.extend(
            [
                "роздільний купальник",
                "купальник роздільний",
                "купальник жіночий роздільний",
                "жіночий купальник роздільний",
            ]
        )
    if facts.has_bikini:
        queries.extend(["купальник жіночий бікіні", "бікіні"])
    if facts.has_bando:
        queries.extend(["купальник бандо", "бандо"])
    if facts.has_push_up:
        queries.extend(["купальник з пуш апом", "купальник з пуш ап", "купальник пуш ап"])
        if facts.has_one_piece:
            queries.append("суцільний купальник з пуш апом")
    if facts.has_underwire:
        queries.extend(["купальник з кісточками", "купальник на кісточках"])
        if facts.has_one_piece:
            queries.append("суцільний купальник з кісточками")
        if facts.has_big_sizes:
            queries.append("купальник великого розміру на кісточках")


def _add_ru_cluster_queries(queries: list[str], facts: ProductFacts) -> None:
    if facts.has_shorts:
        queries.extend(
            ["купальник с шортами", "купальник с шортами и топом", "купальник шорты и топ", "купальник топ с шортами"]
        )
        if facts.has_mayka:
            queries.append("купальник с майкой и шортами")
        if facts.has_split:
            queries.append("купальник раздельный с шортами")
        if facts.allow_full_wording:
            queries.append("купальник с шортами для полных")
        if facts.has_big_sizes:
            queries.append("купальник с шортами больших размеров")
    if facts.has_shaping:
        queries.extend(["купальник с утяжкой", "утягивающий купальник"])
        if facts.allow_full_wording:
            queries.append("утягивающий купальник для полных")
        if facts.has_one_piece:
            queries.extend(["слитный купальник с утяжкой", "сдельный купальник с утяжкой"])
        if facts.has_tummy_shaping:
            queries.append("купальник с утяжкой живота")
            if facts.has_one_piece:
                queries.append("слитный купальник с утяжкой живота")
    if facts.has_high_waist:
        queries.extend(
            [
                "купальник с высокой талией",
                "купальник с высокой посадкой",
                "купальник с завышенной талией",
                "купальник с высокими трусиками",
            ]
        )
        if facts.has_split:
            queries.append("раздельный купальник с высокой талией")
    if facts.has_swim_dress:
        queries.extend(["купальник платье", "купальник-платье", "платье купальник", "купальное платье"])
        if facts.has_big_sizes:
            queries.append("купальник платье больших размеров")
        if facts.allow_full_wording:
            queries.append("купальник платье для полных")
    if facts.has_tankini:
        queries.extend(["купальник танкини", "танкини женский", "танкини купальник"])
    if facts.has_mayka:
        queries.append("купальник с майкой")
    if facts.has_mayka and facts.has_shorts:
        queries.append("купальник майка и шорты")
    if facts.has_one_piece:
        queries.extend(
            [
                "слитный купальник",
                "сдельный купальник",
                "цельный купальник",
                "закрытый купальник",
                "женский слитный купальник",
            ]
        )
    if facts.has_split:
        queries.extend(
            [
                "раздельный купальник",
                "купальник раздельный",
                "купальник женский раздельный",
                "женский раздельный купальник",
            ]
        )
    if facts.has_bikini:
        queries.extend(["купальник женский бикини", "бикини"])
    if facts.has_bando:
        queries.extend(["купальник бандо", "бандо"])
    if facts.has_push_up:
        queries.extend(["купальник пуш ап", "купальник с пуш ап", "купальник с пушапом", "купальник с пуш апом"])
        if facts.has_one_piece:
            queries.append("слитный купальник с пуш апом")
    if facts.has_underwire:
        queries.extend(["купальник с косточками", "купальник на косточках"])
        if facts.has_one_piece:
            queries.append("слитный купальник с косточками")


def _add_uk_plus_size_queries(queries: list[str], facts: ProductFacts) -> None:
    if not facts.has_big_sizes:
        return
    queries.extend(
        [
            "купальник великого розміру",
            "купальники великих розмірів",
            "жіночий купальник великого розміру",
            "жіночі купальники великих розмірів",
            "купальник великих розмірів",
            "купальник батал",
            "купальники батал",
        ]
    )
    if facts.has_big_bust:
        queries.append("купальник на великі груди")
    if facts.allow_full_wording:
        queries.append("купальник для повних")


def _add_ru_plus_size_queries(queries: list[str], facts: ProductFacts) -> None:
    if not facts.has_big_sizes:
        return
    queries.extend(
        [
            "купальник большого размера",
            "купальник больших размеров",
            "купальники больших размеров",
            "женский купальник большого размера",
            "женские купальники больших размеров",
            "купальник батал",
            "купальники батал",
            "купальники батального размера",
        ]
    )
    if facts.has_big_bust:
        queries.append("купальник на большую грудь")
    if facts.allow_full_wording:
        queries.append("купальник для полных")


def _add_uk_color_queries(queries: list[str], facts: ProductFacts) -> None:
    for color in facts.colors_uk:
        queries.extend([f"купальник {color}", f"{color} купальник"])
        if facts.has_one_piece:
            queries.extend(
                [f"{color} суцільний купальник", f"суцільний {color} купальник", f"жіночий суцільний купальник {color}"]
            )
            if facts.has_big_sizes:
                queries.append(f"суцільний {color} купальник великого розміру")
            if facts.allow_full_wording:
                queries.append(f"суцільний {color} купальник для повних")
            if facts.has_underwire:
                queries.append(f"суцільний купальник на кісточках {color}")
        if facts.has_split:
            queries.extend([f"{color} купальник роздільний", f"роздільний {color} купальник"])


def _add_ru_color_queries(queries: list[str], facts: ProductFacts) -> None:
    for color_uk in facts.colors_uk:
        color = COLOR_TRANSLATIONS.get(color_uk, color_uk)
        queries.extend([f"купальник {color}", f"{color} купальник"])
        if facts.has_one_piece:
            queries.extend(
                [f"{color} слитный купальник", f"слитный {color} купальник", f"женский слитный {color} купальник"]
            )
            if facts.has_big_sizes:
                queries.append(f"слитный {color} купальник большого размера")
            if facts.allow_full_wording:
                queries.append(f"слитный {color} купальник для полных")
            if facts.has_underwire:
                queries.append(f"слитный {color} купальник на косточках")
        if facts.has_split:
            queries.extend([f"{color} раздельный купальник", f"раздельный {color} купальник"])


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
    return normalized in {
        "ні",
        "нi",
        "немає",
        "нема",
        "відсутній",
        "відсутня",
        "відсутні",
        "нет",
        "отсутствует",
        "отсутствуют",
        "no",
        "false",
        "0",
    }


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
    if re.fullmatch(r"\d{2,3}", size):
        return int(size) >= 54
    return bool(re.fullmatch(r"(?:[2-9]XL|XXL|XXXL)", size))


def _is_size_query_candidate(size: str) -> bool:
    if re.fullmatch(r"\d{2,3}", size):
        return int(size) >= 50
    return bool(re.fullmatch(r"(?:[2-9]XL|XL|XXL|XXXL)", size))


def _is_strong_plus_size(size: str) -> bool:
    if re.fullmatch(r"\d{2,3}", size):
        return int(size) >= 56
    return bool(re.fullmatch(r"(?:[4-9]XL)", size))


def _size_sort_key(size: str) -> int:
    if re.fullmatch(r"\d{2,3}", size):
        return int(size)
    match = re.fullmatch(r"([2-9])XL", size)
    if match:
        return 100 + int(match.group(1))
    if size == "XXL":
        return 102
    if size == "XXXL":
        return 103
    return 0


def _has_large_cup(product: Product) -> bool:
    values = " ".join((item.cup or "").upper() for item in product.size_table)
    return bool(re.search(r"[D-FGЕЄ]", values))


def _dedupe_and_fit_queries(queries: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for query in queries:
        value = _clean_query(query)
        if not value or value.casefold() in seen:
            continue
        if any(len(word.strip(" ,.;:!?()[]{}")) > MAX_SEARCH_QUERY_WORD_LENGTH for word in value.split()):
            continue
        next_result = [*result, value]
        if len(join_tags(next_result)) > MAX_SEARCH_QUERIES_LENGTH:
            continue
        seen.add(value.casefold())
        result.append(value)
    return result


def _clean_query(query: str) -> str:
    value = _collapse(query).lower()
    if not value or NOISE_RE.search(value):
        return ""
    return value
