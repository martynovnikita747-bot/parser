"""Интерактивный редактор записи в консоли."""
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Protocol

from .exceptions import UserAbort
from .models import FieldSpec, Record


_HELP = """\
  Enter — оставить текущее значение
  -     — очистить поле
  !     — пропустить (оставить как есть)
  ?     — помощь
  q     — прервать работу""".rstrip()


class RecordEditor(Protocol):
    def edit(
        self,
        record: Mapping[str, str],
        editable_keys: Iterable[str] | None = None,
    ) -> Record: ...


class FieldEditor:
    """Полу-ручной ввод: спрашивает только разрешённые поля, валидирует, поддерживает команды.

    Функции ``prompt`` и ``output`` внедряются снаружи — это делает класс
    полностью тестируемым без реального stdin/stdout.
    """

    def __init__(
        self,
        fields: Sequence[FieldSpec],
        *,
        validate: bool = True,
        prompt: Callable[[str], str] = input,
        output: Callable[[str], None] = print,
    ) -> None:
        self._fields = tuple(fields)
        self._validate = validate
        self._prompt = prompt
        self._output = output

    def edit(
        self,
        record: Mapping[str, str],
        editable_keys: Iterable[str] | None = None,
    ) -> Record:
        allowed = None if editable_keys is None else set(editable_keys)
        updated: Record = dict(record)
        for spec in self._fields:
            if not spec.editable:
                continue
            if allowed is not None and spec.key not in allowed:
                continue
            updated[spec.key] = self._ask(spec, str(record.get(spec.key, "")))
        return updated

    # ------------------------------------------------------------------ internals
    def _ask(self, spec: FieldSpec, current: str) -> str:
        while True:
            mark = " *" if spec.required else ""
            shown = current or "—"
            raw = self._prompt(f"  {spec.label}{mark} [{shown}]: ").strip()

            if raw == "":
                if spec.required and not current:
                    self._output("    ! поле обязательное")
                    continue
                return current
            if raw == "?":
                self._output(_HELP)
                continue
            if raw == "-":
                if spec.required:
                    self._output("    ! обязательное поле нельзя очистить")
                    continue
                return ""
            if raw == "!":
                return current
            if raw.lower() == "q":
                raise UserAbort
            if self._validate and spec.validator:
                error = spec.validator(raw)
                if error:
                    self._output(f"    ! {error}")
                    continue
            return raw