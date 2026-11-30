class TetrisError(Exception):
    """Базовое исключение для всех ошибок приложения"""


class InvalidConfigError(TetrisError):
    """Ошибка некорректной конфигурации (размеры поля, неизвестная фигура и т.п.)"""


class InvalidStateTransitionError(TetrisError):
    """Попытка выполнить действие, недопустимое в текущем состоянии игры"""


class StorageError(TetrisError):
    """Ошибки чтения или записи файлов настроек и рекордов"""