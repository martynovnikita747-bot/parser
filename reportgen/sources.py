"""Источники данных."""
from __future__ import annotations

import json
import shutil
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Protocol

from .exceptions import DataSourceError
from .models import Record


class ContractorSource(Protocol):
    """Абстрактный источник записей о контрагентах."""

    def load(self) -> list[Record]: ...
    def save(self, records: Sequence[Mapping[str, str]]) -> None: ...


class JsonFileSource:
    """Чтение/запись списка записей в JSON-файл (UTF-8, атомарно)."""

    def __init__(self, path: Path, *, encoding: str = "utf-8") -> None:
        self._path = path
        self._encoding = encoding

    @property
    def path(self) -> Path:
        return self._path

    def load(self) -> list[Record]:
        try:
            raw = self._path.read_text(encoding=self._encoding)
        except OSError as exc:
            raise DataSourceError(f"не удалось прочитать {self._path}: {exc}") from exc
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise DataSourceError(f"некорректный JSON в {self._path}: {exc}") from exc
        if not isinstance(data, list):
            raise DataSourceError(f"{self._path}: ожидался массив объектов")

        records: list[Record] = []
        for idx, item in enumerate(data, 1):
            if not isinstance(item, dict):
                raise DataSourceError(f"{self._path}: элемент {idx} должен быть объектом")
            records.append({str(k): "" if v is None else str(v) for k, v in item.items()})
        return records

    def save(self, records: Sequence[Mapping[str, str]]) -> None:
        payload = json.dumps(list(records), ensure_ascii=False, indent=2)
        tmp = self._path.with_suffix(self._path.suffix + ".tmp")
        try:
            tmp.write_text(payload, encoding=self._encoding)
            tmp.replace(self._path)
        except OSError as exc:
            raise DataSourceError(f"не удалось записать {self._path}: {exc}") from exc

    def backup(self) -> Path | None:
        """Делает копию файла перед перезаписью. Возвращает путь к копии."""
        if not self._path.exists():
            return None
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        dst = self._path.with_name(f"{self._path.stem}.backup-{stamp}{self._path.suffix}")
        try:
            shutil.copy2(self._path, dst)
        except OSError as exc:
            raise DataSourceError(f"не удалось сделать бэкап {self._path}: {exc}") from exc
        return dst