"""Доменные модели."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

#: Валидатор: возвращает текст ошибки или None, если значение корректно.
Validator = Callable[[str], str | None]

#: Одна запись — плоский словарь строк (значения из JSON уже приведены).
Record = dict[str, str]


@dataclass(frozen=True, slots=True)
class FieldSpec:
    """Описание поля шаблона."""

    key: str
    label: str
    required: bool = False
    editable: bool = True
    validator: Validator | None = None