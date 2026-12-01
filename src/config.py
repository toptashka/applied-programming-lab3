from enum import Enum

# Размеры игрового стакана (в клетках)
BOARD_ROWS: int = 20
BOARD_COLS: int = 10

# Псевдоним типа для читаемости аннотаций: неизменяемая матрица из 0 и 1
ShapeMatrix = tuple[tuple[int, ...], ...]


# Перечисление всех семи классических фигур Тетриса
class TetrominoType(Enum):
    LINE = "line"          # палка (I)
    SQUARE = "square"      # квадрат (O)
    T_SHAPE = "t_shape"    # буква T
    S_SHAPE = "s_shape"    # зигзаг S
    Z_SHAPE = "z_shape"    # зигзаг Z
    J_SHAPE = "j_shape"    # уголок J
    L_SHAPE = "l_shape"    # уголок L


# Стартовые матрицы фигур (используем квадратные матрицы, чтобы поворот работал чисто)
TETROMINO_SHAPES: dict[TetrominoType, ShapeMatrix] = {
    TetrominoType.LINE: (
        (0, 0, 0, 0),
        (1, 1, 1, 1),
        (0, 0, 0, 0),
        (0, 0, 0, 0),
    ),
    TetrominoType.SQUARE: (
        (1, 1),
        (1, 1),
    ),
    TetrominoType.T_SHAPE: (
        (1, 1, 1),
        (0, 1, 0),
        (0, 0, 0),
    ),
    TetrominoType.S_SHAPE: (
        (0, 1, 1),
        (1, 1, 0),
        (0, 0, 0),
    ),
    TetrominoType.Z_SHAPE: (
        (1, 1, 0),
        (0, 1, 1),
        (0, 0, 0),
    ),
    TetrominoType.J_SHAPE: (
        (0, 1, 0),
        (0, 1, 0),
        (1, 1, 0),
    ),
    TetrominoType.L_SHAPE: (
        (0, 1, 0),
        (0, 1, 0),
        (0, 1, 1),
    )
}

class GameState(Enum):
    MENU = "menu"
    PLAYING = "playing"
    PAUSED = "paused"
    GAME_OVER = "game_over"

LINE_CLEAR_POINTS: dict[int, int] = {
    1: 100,
    2: 300,
    3: 500,
    4: 800,
}

# Сколько сгоревших линий нужно для перехода на следующий уровень
LINES_PER_LEVEL: int = 10

# Скорость падения в миллисекундах (чем меньше интервал, тем быстрее падает фигура)
BASE_FALL_INTERVAL_MS: int = 800
FALL_INTERVAL_STEP_MS: int = 70
MIN_FALL_INTERVAL_MS: int = 100

# Бонусные очки за каждую пройденную клетку при мгновенном сбросе
HARD_DROP_POINTS_PER_CELL: int = 2

AUTHOR_SIGNATURE: str = "BY TOPTALOV MAXIM"
DEFAULT_HIGH_SCORE: int = 0

# Базовые размеры
BASE_CANVAS_WIDTH: int = 540
BASE_CANVAS_HEIGHT: int = 640

# Множители масштаба интерфейса
UI_SCALES: dict[str, float] = {
    "small": 0.85,
    "medium": 1.0,
    "large": 1.25,
}

# Цвета 7 фигур
MODERN_PIECE_COLORS: dict[TetrominoType, str] = {
    TetrominoType.T_SHAPE: "#A855F7",
    TetrominoType.LINE: "#06C4D4",
    TetrominoType.Z_SHAPE: "#EF4444",
    TetrominoType.L_SHAPE: "#F59E0B",
    TetrominoType.SQUARE: "#EAB308",
    TetrominoType.J_SHAPE: "#2563EB",
    TetrominoType.S_SHAPE: "#27C94F",
}

# темы оформления
THEMES: dict[str, dict[str, object]] = {
    "classic_lcd": {
        "style": "retro",
        "bg": "#CADC9F",
        "surface": "#CADC9F",
        "board_bg": "#C1D494",
        "muted": "#8BAC0F",
        "secondary": "#306230",
        "ink": "#0F380F",
        "accent": "#0F380F",
        "accent_ink": "#CADC9F",
    },
    "pocket_gray": {
        "style": "retro",
        "bg": "#E2E8E2",
        "surface": "#E2E8E2",
        "board_bg": "#D5DDD5",
        "muted": "#A7B4A7",
        "secondary": "#576457",
        "ink": "#182018",
        "accent": "#182018",
        "accent_ink": "#E2E8E2",
    },
    "electronika": {
        "style": "retro",
        "bg": "#091409",
        "surface": "#091409",
        "board_bg": "#0D1E0D",
        "muted": "#193D19",
        "secondary": "#38A638",
        "ink": "#5CFF5C",
        "accent": "#5CFF5C",
        "accent_ink": "#091409",
    },
    "amber_crt": {
        "style": "retro",
        "bg": "#171005",
        "surface": "#171005",
        "board_bg": "#1F1607",
        "muted": "#3F2A0A",
        "secondary": "#B87A14",
        "ink": "#FFB000",
        "accent": "#FFB000",
        "accent_ink": "#171005",
    },
    "modern": {
        "style": "modern",
        "bg": "#111111",
        "surface": "#1A1A1A",
        "board_bg": "#161616",
        "muted": "#303030",
        "secondary": "#8A8A8A",
        "ink": "#F4F4F4",
        "accent": "#F4F4F4",
        "accent_ink": "#111111",
    },
}

# Действия по умолчанию
DEFAULT_KEYBINDS: dict[str, str] = {
    "move_left": "K_LEFT",
    "move_right": "K_RIGHT",
    "soft_drop": "K_DOWN",
    "rotate": "K_UP",
    "hard_drop": "K_SPACE",
    "pause": "K_p",
}

LANGUAGES: tuple[str, ...] = ("en", "ru")

TRANSLATIONS: dict[str, dict[str, str]] = {
    "en": {
        "play": "PLAY",
        "settings": "SETTINGS",
        "exit": "EXIT",
        "continue": "CONTINUE",
        "new_game": "NEW GAME",
        "back": "BACK",
        "display": "DISPLAY",
        "windowed": "WINDOWED",
        "fullscreen": "FULLSCREEN",
        "ui_scale": "UI SCALE",
        "scale_small": "SMALL",
        "scale_medium": "MEDIUM",
        "scale_large": "LARGE",
        "theme": "THEME",
        "language": "LANGUAGE",
        "lang_name": "ENGLISH",
        "controls": "CONTROLS",
        "reset_defaults": "RESET DEFAULTS",
        "next": "NEXT",
        "score": "SCORE",
        "level": "LEVEL",
        "lines": "LINES",
        "paused": "PAUSED",
        "resume": "RESUME",
        "restart": "RESTART",
        "main_menu": "MAIN MENU",
        "game_over": "GAME OVER",
        "play_again": "PLAY AGAIN",
        "start_game": "START GAME",
        "configure": "CONFIGURE",
        "move_left": "MOVE LEFT",
        "move_right": "MOVE RIGHT",
        "soft_drop": "SOFT DROP",
        "rotate": "ROTATE",
        "hard_drop": "HARD DROP",
        "pause": "PAUSE",
        "press_key": "PRESS...",
        "hint_menu": "[UP/DOWN] MOVE    [ENTER] SELECT",
        "hint_settings": "[LEFT/RIGHT] CHANGE    [ESC] BACK",
        "hint_controls": "[ENTER] REBIND    [ESC] CANCEL",
        "theme_classic_lcd": "CLASSIC",
        "theme_pocket_gray": "POCKET",
        "theme_electronika": "ELECTRONIKA",
        "theme_amber_crt": "AMBER CRT",
        "theme_modern": "MODERN",
        "countdown_start": "START!",
    },
    "ru": {
        "play": "ИГРАТЬ",
        "settings": "НАСТРОЙКИ",
        "exit": "ВЫХОД",
        "continue": "ПРОДОЛЖИТЬ",
        "new_game": "НОВАЯ ИГРА",
        "back": "НАЗАД",
        "display": "ЭКРАН",
        "windowed": "ОКОННЫЙ",
        "fullscreen": "ПОЛНЫЙ",
        "ui_scale": "МАСШТАБ",
        "scale_small": "МАЛЫЙ",
        "scale_medium": "СРЕДНИЙ",
        "scale_large": "БОЛЬШОЙ",
        "theme": "ТЕМА",
        "language": "ЯЗЫК",
        "lang_name": "РУССКИЙ",
        "controls": "УПРАВЛЕНИЕ",
        "reset_defaults": "СБРОСИТЬ",
        "next": "ДАЛЕЕ",
        "score": "СЧЁТ",
        "level": "УРОВЕНЬ",
        "lines": "ЛИНИИ",
        "paused": "ПАУЗА",
        "resume": "ПРОДОЛЖИТЬ",
        "restart": "ЗАНОВО",
        "main_menu": "В МЕНЮ",
        "game_over": "ИГРА ОКОНЧЕНА",
        "play_again": "ИГРАТЬ СНОВА",
        "start_game": "НАЧАТЬ ИГРУ",
        "configure": "НАСТРОИТЬ",
        "move_left": "ВЛЕВО",
        "move_right": "ВПРАВО",
        "soft_drop": "ВНИЗ",
        "rotate": "ПОВОРОТ",
        "hard_drop": "СБРОС",
        "pause": "ПАУЗА",
        "press_key": "КЛАВИША...",
        "hint_menu": "[ВВЕРХ/ВНИЗ] ВЫБОР   [ENTER] ОК",
        "hint_settings": "[ВЛЕВО/ВПРАВО] СМЕНА   [ESC] НАЗАД",
        "hint_controls": "[ENTER] НАЗНАЧИТЬ   [ESC] ОТМЕНА",
        "theme_classic_lcd": "КЛАССИКА",
        "theme_pocket_gray": "ПОКЕТ",
        "theme_electronika": "ЭЛЕКТРОНИКА",
        "theme_amber_crt": "ЯНТАРЬ",
        "theme_modern": "МОДЕРН",
        "countdown_start": "СТАРТ!",
    },
}