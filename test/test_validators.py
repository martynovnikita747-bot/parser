import pytest

from reportgen.validators import validate_amount, validate_date, validate_inn, validate_kpp


@pytest.mark.parametrize("value", ["7701234567", "770123456789"])
def test_inn_ok(value: str) -> None:
    assert validate_inn(value) is None


@pytest.mark.parametrize("value", ["", "123", "abcdefghij", "77012345678"])
def test_inn_bad(value: str) -> None:
    assert validate_inn(value) is not None


@pytest.mark.parametrize("value", ["770123456"])
def test_kpp_ok(value: str) -> None:
    assert validate_kpp(value) is None


@pytest.mark.parametrize("value", ["", "123", "77012345X"])
def test_kpp_bad(value: str) -> None:
    assert validate_kpp(value) is not None


@pytest.mark.parametrize("value", ["30.11.2026", "01.01.2020"])
def test_date_ok(value: str) -> None:
    assert validate_date(value) is None


@pytest.mark.parametrize("value", ["", "2026-11-30", "30/11/2026"])
def test_date_bad(value: str) -> None:
    assert validate_date(value) is not None


@pytest.mark.parametrize("value", ["150 000,00", "150000.00", "1000"])
def test_amount_ok(value: str) -> None:
    assert validate_amount(value) is None


@pytest.mark.parametrize("value", ["", "abc", "1 000 000 руб"])
def test_amount_bad(value: str) -> None:
    assert validate_amount(value) is not None