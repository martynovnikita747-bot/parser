"""Иммутабельная конфигурация приложения."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Config:
    template: Path
    data: Path
    out_dir: Path
    log_file: Path
    auto: bool = False
    preview: bool = False
    dry_run: bool = False
    save_edits: bool = False
    validate: bool = True
    fields: tuple[str, ...] = ()