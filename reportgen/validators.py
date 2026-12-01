"""Простые валидаторы значений полей."""
from __future__ import annotations

import re
from datetime import datetime


_INN_RE = re.compile(r"\d{10}|\d{12}")
_KPP_RE = re.compile(r"\d{9}")
_AMOUNT_RE = re.compile(r"\d{1,3}(?:[ \u00a0]\d{3})*(?:[.,]\d{1,2})?")


def validate_inn(value: str) -> str | None:
    return None if _INN_RE.fullmatch(value) else "ИНН должен содержать 10 или 12 цифр"


def validate_kpp(value: str) -> str | None:
    return None if _KPP_RE.fullmatch(value) else "КПП должен содержать 9 цифр"


def validate_date(value: str) -> str | None:
    try:
        datetime.strptime(value, "%d.%m.%Y")
    except ValueError:
        return "Дата должна быть в формате ДД.ММ.ГГГГ"
    return None


def validate_amount(value: str) -> str | None:
    return None if _AMOUNT_RE.fullmatch(value) else "Сумма в формате '150 000,00'"