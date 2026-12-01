"""Иерархия исключений проекта."""


class ReportGenError(Exception):
    """Базовое исключение для всех ошибок приложения."""


class ConfigError(ReportGenError):
    """Неверные аргументы CLI или конфигурация."""


class DataSourceError(ReportGenError):
    """Ошибка чтения или записи источника данных."""


class TemplateError(ReportGenError):
    """Ошибка разбора шаблона или рендеринга документа."""


class UserAbort(ReportGenError):
    """Пользователь прервал интерактивный ввод (команда q)."""