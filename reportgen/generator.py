"""Оркестратор: связывает источник, редактор и рендерер."""
from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from .editor import RecordEditor
from .exceptions import TemplateError, UserAbort
from .models import FieldSpec, Record
from .renderers import Renderer, safe_filename

LOG = logging.getLogger("reportgen.generator")

class Status(str, Enum):
    OK = "ок"
    DRY_RUN = "dry-run"
    MISSING_REQUIRED = "нет обязательных полей"
    ABORTED = "прервано"
    ERROR = "ошибка"

@dataclass(slots=True)
class GenerationResult:
    name: str
    status: Status
    output: Path | None = None
    error: str | None = None

@dataclass(slots=True)
class GenerationOutcome:
    results: list[GenerationResult] = field(default_factory=list)
    records: list[Record] = field(default_factory=list)

class ReportGenerator:
    """Генерирует документы по списку записей. Зависимости внедряются через конструктор."""

    def __init__(
        self,
        *,
        renderer: Renderer,
        fields: Sequence[FieldSpec],
        out_dir: Path,
        editor: RecordEditor | None = None,
        editable_keys: set[str] | None = None,
        dry_run: bool = False,
        preview: bool = False,
        preview_max_lines: int = 20,
    ) -> None:
        self._renderer = renderer
        self._fields = tuple(fields)
        self._out_dir = out_dir
        self._editor = editor
        self._editable_keys = editable_keys
        self._dry_run = dry_run
        self._preview = preview
        self._preview_max_lines = preview_max_lines

    def generate(self, records: Sequence[Record]) -> GenerationOutcome:
        outcome = GenerationOutcome()

        for idx, original in enumerate(records, 1):
            name = original.get("name") or f"Запись {idx}"
            print(f"\n=== [{idx}/{len(records)}] {name} ===")

            record = dict(original)

            try:
                if self._editor is not None:
                    record = self._editor.edit(record, self._editable_keys)
            except UserAbort:
                outcome.results.append(GenerationResult(name, Status.ABORTED))
                outcome.records.append(record)
                break

            missing = [f.label for f in self._fields
                       if f.required and not record.get(f.key, "").strip()]
            if missing:
                LOG.warning("%s: пропущено, нет обязательных полей: %s",
                            name, ", ".join(missing))
                outcome.results.append(GenerationResult(name, Status.MISSING_REQUIRED))
                outcome.records.append(record)
                continue

            try:
                if self._preview:
                    print("  --- предпросмотр ---")
                    text = self._renderer.preview(record, self._preview_max_lines)
                    print("  " + text.replace("\n", "\n  "))
                    print("  --------------------")

                if self._dry_run:
                    outcome.results.append(GenerationResult(name, Status.DRY_RUN))
                else:
                    output = self._output_path(record, idx)
                    self._renderer.render(record, output)
                    LOG.info("%s: сохранено → %s", name, output)
                    outcome.results.append(GenerationResult(name, Status.OK, output=output))
            except TemplateError as exc:
                LOG.error("%s: %s", name, exc)
                outcome.results.append(GenerationResult(name, Status.ERROR, error=str(exc)))

            outcome.records.append(record)

        outcome.records.extend(records[len(outcome.records):])
        return outcome

    def _output_path(self, record: Mapping[str, str], idx: int) -> Path:
        base = safe_filename(record.get("inn") or record.get("name") or f"row_{idx}")
        return self._out_dir / f"report_{base}.docx"