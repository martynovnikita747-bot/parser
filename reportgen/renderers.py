"""Рендеринг документов по шаблону."""
from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path
from typing import Protocol

from docxtpl import DocxTemplate

from .exceptions import TemplateError
from .models import Record


_ILLEGAL = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def safe_filename(value: str, fallback: str = "contractor") -> str:
    cleaned = _ILLEGAL.sub("_", value).strip(" .")
    return cleaned[:120] or fallback


def _atomic_save(tpl: DocxTemplate, path: Path) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    try:
        tpl.save(str(tmp))
        tmp.replace(path)
    except OSError as exc:
        raise TemplateError(f"не удалось сохранить {path}: {exc}") from exc


class Renderer(Protocol):
    def render(self, record: Mapping[str, str], output: Path) -> None: ...
    def preview(self, record: Mapping[str, str], max_lines: int = 20) -> str: ...
    def required_variables(self) -> set[str]: ...


class DocxRenderer:
    """Рендерит .docx через docxtpl. Экземпляр шаблона создаётся на каждый вызов,
    потому что DocxTemplate мутирует своё состояние после .render()."""

    def __init__(self, template: Path) -> None:
        if not template.exists():
            raise TemplateError(f"шаблон не найден: {template}")
        self._template = template

    def required_variables(self) -> set[str]:
        try:
            tpl = DocxTemplate(str(self._template))
            return set(tpl.get_undeclared_template_variables())
        except Exception as exc:  # docxtpl пробрасывает разные типы
            raise TemplateError(f"не удалось разобрать шаблон {self._template}: {exc}") from exc

    def render(self, record: Mapping[str, str], output: Path) -> None:
        try:
            tpl = DocxTemplate(str(self._template))
            tpl.render(dict(record))
        except Exception as exc:
            raise TemplateError(f"ошибка рендеринга {self._template}: {exc}") from exc
        _atomic_save(tpl, output)

    def preview(self, record: Mapping[str, str], max_lines: int = 20) -> str:
        try:
            tpl = DocxTemplate(str(self._template))
            tpl.render(dict(record))
            lines = [p.text for p in tpl.docx.paragraphs if p.text.strip()]
        except Exception as exc:
            raise TemplateError(f"ошибка предпросмотра: {exc}") from exc
        if len(lines) > max_lines:
            lines = lines[:max_lines] + [f"... (ещё {len(lines) - max_lines} строк)"]
        return "\n".join(lines)