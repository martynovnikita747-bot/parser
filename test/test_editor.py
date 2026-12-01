import pytest

from reportgen.editor import FieldEditor
from reportgen.exceptions import UserAbort
from reportgen.models import FieldSpec
from reportgen.validators import validate_inn


def make_editor(inputs: list[str], *, validate: bool = True) -> tuple[FieldEditor, list[str]]:
    iterator = iter(inputs)
    output: list[str] = []
    editor = FieldEditor(
        [
            FieldSpec("name", "Наименование", required=True),
            FieldSpec("inn", "ИНН", required=True, validator=validate_inn),
        ],
        validate=validate,
        prompt=lambda _msg: next(iterator),
        output=output.append,
    )
    return editor, output


def test_enter_keeps_current_value() -> None:
    editor, _ = make_editor(["", ""])
    result = editor.edit({"name": "ООО Ромашка", "inn": "7701234567"})
    assert result == {"name": "ООО Ромашка", "inn": "7701234567"}


def test_dash_clears_optional_field() -> None:
    editor = FieldEditor(
        [FieldSpec("address", "Адрес")],
        prompt=lambda _: "-",
        output=lambda _: None,
    )
    assert editor.edit({"address": "Москва"})["address"] == ""


def test_required_field_rejects_clear() -> None:
    editor, output = make_editor(["-", ""])
    result = editor.edit({"name": "X", "inn": "7701234567"})
    assert result["name"] == "X"
    assert any("обязательное" in line for line in output)


def test_invalid_value_is_retried() -> None:
    editor, output = make_editor(["", "123", "7701234567"])
    result = editor.edit({"name": "X", "inn": "7701234567"})
    assert result["inn"] == "7701234567"
    assert any("ИНН" in line for line in output)


def test_quit_raises() -> None:
    editor, _ = make_editor(["q"])
    with pytest.raises(UserAbort):
        editor.edit({"name": "X", "inn": "7701234567"})


def test_editable_keys_restricts_prompting() -> None:
    asked: list[str] = []

    def prompt(msg: str) -> str:
        asked.append(msg)
        return ""

    editor = FieldEditor(
        [FieldSpec("a", "A"), FieldSpec("b", "B"), FieldSpec("c", "C")],
        prompt=prompt,
        output=lambda _: None,
    )
    editor.edit({"a": "", "b": "", "c": ""}, editable_keys={"b"})
    assert len(asked) == 1 and "B" in asked[0]