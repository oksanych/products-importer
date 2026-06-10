from __future__ import annotations

import json
import re

from src.prom_contract import MAX_SEARCH_QUERIES_LENGTH, MAX_SEARCH_QUERY_WORD_LENGTH


class TagsValidationError(ValueError):
    pass


def parse_tags_json(raw_value: str | None) -> list[str] | None:
    if not raw_value:
        return None

    try:
        parsed = json.loads(raw_value)
    except json.JSONDecodeError as error:
        raise TagsValidationError("Invalid tags JSON.") from error

    if not isinstance(parsed, list):
        raise TagsValidationError("Tags value must be a list.")

    tags = sanitize_tags(parsed)
    return tags or None


def sanitize_tags(values: list[object]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()

    for item in values:
        if not isinstance(item, str):
            continue

        value = normalize_tag(item)
        if not value:
            continue

        normalized = value.casefold()
        if normalized in seen:
            continue

        validate_tag_words(value)
        seen.add(normalized)
        result.append(value)

    validate_joined_tags_length(result)
    return result


def normalize_tag(value: str) -> str:
    return " ".join(value.strip().split())


def validate_tag_words(value: str) -> None:
    for word in value.split():
        cleaned = re.sub(r"^[\W_]+|[\W_]+$", "", word, flags=re.UNICODE)
        if len(cleaned) > MAX_SEARCH_QUERY_WORD_LENGTH:
            raise TagsValidationError(
                f"Each search query word must be {MAX_SEARCH_QUERY_WORD_LENGTH} characters or shorter."
            )


def validate_joined_tags_length(values: list[str]) -> None:
    if len(join_tags(values)) > MAX_SEARCH_QUERIES_LENGTH:
        raise TagsValidationError(
            f"Search queries field is longer than {MAX_SEARCH_QUERIES_LENGTH} characters."
        )


def join_tags(values: list[str] | None) -> str:
    if not values:
        return ""
    return ", ".join(values)
