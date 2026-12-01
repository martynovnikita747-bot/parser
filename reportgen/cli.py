"""Точка входа CLI."""
from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence
from pathlib import Path

from .config import Config
from .editor import FieldEditor
from .exceptions import ConfigError, ReportGenError
from .generator import GenerationOutcome, GenerationResult, ReportGenerator, Status
from .models import FieldSpec
from .renderers import DocxRenderer
from .sources import JsonFileSource
from .validators import validate_amount, validate_date, validate_inn, validate_kpp

LOG = logging.getLogger("reportgen")

EXIT_OK = 0
EXIT_PARTIAL = 1
EXIT_CONFIG = 2
EXIT_ABORTED = 130

FIELD_CATALOG: tuple[FieldSpec, ...] = (
    FieldSpec("name", "Наименование", required=True),
    FieldSpec("inn", "ИНН", required=True, validator=validate_inn),
    FieldSpec("kpp", "КПП", validator=validate_kpp),
    FieldSpec("address", "Адрес"),
    FieldSpec("contract_no", "№ договора", required=True),
    FieldSpec("date", "Дата", validator=validate_date),
    FieldSpec("amount", "Сумма", validator=validate_amount),
)
FIELD_INDEX = {f.key: f for f in FIELD_CATALOG}

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="reportgen",
        description="Генератор отчётов по контрагентам (полу-ручной режим)",
    )
    p.add_argument("--version", action="version", version="reportgen 0.1.0")
    p.add_argument("--template", type=Path, default=Path("template.docx"))
    p.add_argument("--data", type=Path, default=Path("contractors.json"))
    p.add_argument("--outdir", type=Path, default=Path("output"))
    p.add_argument("--log", dest="log_file", type=Path, default=Path("generate.log"))
    p.add_argument("--auto", action="store_true", help="без вопросов, всё из данных")
    p.add_argument("--preview", action="store_true", help="показывать предпросмотр")
    p.add_argument("--dry-run", action="store_true", help="ничего не сохранять")
    p.add_argument("--save-edits", action="store_true",
                   help="сохранить правки обратно в файл данных (с бэкапом)")
    p.add_argument("--no-validate", action="store_true", help="отключить валидацию")
    p.add_argument("--fields", default="",
                   help="ключи через запятую — редактировать только их")
    return p

def parse_config(argv: Sequence[str]) -> Config:
    ns = build_parser().parse_args(list(argv))
    fields = tuple(x.strip() for x in ns.fields.split(",") if x.strip())
    return Config(
        template=ns.template,
        data=ns.data,
        out_dir=ns.outdir,
        log_file=ns.log_file,
        auto=ns.auto,
        preview=ns.preview,
        dry_run=ns.dry_run,
        save_edits=ns.save_edits,
        validate=not ns.no_validate,
        fields=fields,
    )

def setup_logging(config: Config) -> None:
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s", "%H:%M:%S")
    root = logging.getLogger("reportgen")
    root.setLevel(logging.INFO)
    root.handlers.clear()

    stream = logging.StreamHandler()
    stream.setFormatter(fmt)
    root.addHandler(stream)

    try:
        file_handler = logging.FileHandler(config.log_file, encoding="utf-8")
    except OSError as exc:
        root.warning("лог-файл недоступен (%s): %s", config.log_file, exc)
        return
    file_handler.setFormatter(fmt)
    root.addHandler(file_handler)

def _build_editor(config: Config) -> tuple[FieldEditor | None, set[str] | None]:
    if config.auto:
        return None, None
    if config.fields:
        unknown = set(config.fields) - set(FIELD_INDEX)
        if unknown:
            raise ConfigError(f"неизвестные поля: {', '.join(sorted(unknown))}")
        editable_keys: set[str] | None = set(config.fields)
    else:
        editable_keys = None
    return FieldEditor(FIELD_CATALOG, validate=config.validate), editable_keys

def _print_summary(results: Sequence[GenerationResult]) -> None:
    width = 40
    print("\n" + "=" * 60)
    print(f"{'Контрагент':<{width}} {'Статус'}")
    print("-" * 60)
    for r in results:
        print(f"{r.name[:width]:<{width}} {r.status.value}")
    print("=" * 60)
    ok = sum(1 for r in results if r.status == Status.OK)
    print(f"успешно: {ok} / {len(results)}")

def run(config: Config) -> int:
    source = JsonFileSource(config.data)
    renderer = DocxRenderer(config.template)
def run(config: Config) -> int:
    source = JsonFileSource(config.data)
    renderer = DocxRenderer(config.template)
    records = source.load()
    LOG.info("загружено записей: %d", len(records))
    if not records:
        LOG.warning("нет данных для генерации")
        return EXIT_OK

    missing_vars = renderer.required_variables() - set(records[0])
    if missing_vars:
        LOG.warning("в шаблоне есть плейсхолдеры без данных: %s",
                    ", ".join(sorted(missing_vars)))

    editor, editable_keys = _build_editor(config)
    config.out_dir.mkdir(parents=True, exist_ok=True)

    generator = ReportGenerator(
        renderer=renderer,
        editor=editor,
        fields=FIELD_CATALOG,
        out_dir=config.out_dir,
        editable_keys=editable_keys,
        dry_run=config.dry_run,
        preview=config.preview,
    )
    outcome: GenerationOutcome = generator.generate(records)
    _print_summary(outcome.results)

    if config.save_edits and editor is not None:
        if outcome.records != records:
            bak = source.backup()
            if bak:
                LOG.info("бэкап данных → %s", bak)
            source.save(outcome.records)
            LOG.info("правки сохранены в %s", source.path)

    statuses = {r.status for r in outcome.results}
    if Status.ABORTED in statuses:
        return EXIT_ABORTED
    if statuses <= {Status.OK, Status.DRY_RUN}:
        return EXIT_OK
    return EXIT_PARTIAL

def main(argv: Sequence[str] | None = None) -> int:
    try:
        config = parse_config(argv if argv is not None else sys.argv[1:])
    except ConfigError as exc:
        print(f"ошибка конфигурации: {exc}", file=sys.stderr)
        return EXIT_CONFIG

    setup_logging(config)

    try:
        return run(config)
    except KeyboardInterrupt:
        LOG.warning("прервано (Ctrl+C)")
        return EXIT_ABORTED
    except ReportGenError as exc:
        LOG.error("%s", exc)
        return EXIT_CONFIG

if __name__ == "__main__":
    raise SystemExit(main())