"""Assembles Prom search queries from detected product facts.

Query ORDER is part of the output contract: _dedupe_and_fit_queries
greedily fits queries into the 1024-character budget, so reordering
changes which queries survive. Behavior is locked by
tests/test_search_keywords_characterization.py.
"""

from __future__ import annotations

from src.models.product import Product
from src.normalizer._text_utils import collapse_text as _collapse
from src.normalizer.product_facts import ProductFacts, detect_facts
from src.normalizer.search_lexicon import COLOR_TRANSLATIONS, NOISE_RE
from src.normalizer.tags import join_tags
from src.prom_contract import MAX_SEARCH_QUERIES_LENGTH, MAX_SEARCH_QUERY_WORD_LENGTH

__all__ = ["ProductFacts", "detect_facts", "search_queries"]


def search_queries(product: Product, language: str) -> str:
    facts = detect_facts(product)
    queries = _queries_for_language(facts, "ru" if language == "ru" else "uk")
    return join_tags(_dedupe_and_fit_queries(queries))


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
            # Deliberate skip-and-continue: an over-budget query is dropped,
            # but shorter queries later in the list may still be admitted.
            continue
        seen.add(value.casefold())
        result.append(value)
    return result


def _clean_query(query: str) -> str:
    value = _collapse(query).lower()
    if not value or NOISE_RE.search(value):
        return ""
    return value
