from __future__ import annotations

from typing import Tuple, TypedDict, Union

CellValue = Union[str, int, None]
Characteristic = Tuple[str, str, str]


class XlsxRow(TypedDict, total=False):
    _product_id: str
    _characteristics: list[Characteristic]
    Код_товару: str
    Назва_позиції: str
    Назва_позиції_укр: str
    Пошукові_запити: str
    Пошукові_запити_укр: str
    Опис: str
    Опис_укр: str
    Тип_товару: str
    Ціна: str | int
    Валюта: str
    Посилання_зображення: str
    Номер_групи: int
    Назва_групи: str
    Унікальний_ідентифікатор: str
    Ідентифікатор_товару: str
    Ідентифікатор_групи: str
    ID_групи_різновидів: int
