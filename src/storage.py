import json
from pathlib import Path
from typing import Any

from src import exceptions
from src.config import (
    DEFAULT_HIGH_SCORE,
    DEFAULT_KEYBINDS,
    LANGUAGES,
    THEMES,
    UI_SCALES,
    GameState,
    TetrominoType,
)
from src.engine import GameEngine
from src.models import Board, Tetromino

DEFAULT_SAVE_PATH: Path = Path(__file__).resolve().parents[1] / "save_data.json"


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def create_default_data() -> dict[str, Any]:
    return {
        "settings": {
            "theme_key": "classic_lcd",
            "lang": "en",
            "ui_scale_key": "medium",
            "is_fullscreen": False,
            "keybinds": dict(DEFAULT_KEYBINDS),
        },
        "high_score": DEFAULT_HIGH_SCORE,
        "session": None,
    }


def _serialize_piece(piece: Tetromino) -> dict[str, Any]:
    return {
        "type": piece.piece_type.value,
        "row": piece.row,
        "col": piece.col,
        "matrix": [list(row) for row in piece.matrix],
    }


def _deserialize_piece(raw_piece: Any) -> Tetromino:
    if not isinstance(raw_piece, dict):
        raise exceptions.StorageError("Invalid piece format in save file")

    try:
        piece_type = TetrominoType(raw_piece["type"])
        piece = Tetromino(piece_type, row=raw_piece["row"], col=raw_piece["col"])
        raw_matrix = raw_piece["matrix"]
    except (KeyError, ValueError, TypeError, exceptions.InvalidConfigError) as exc:
        raise exceptions.StorageError(f"Corrupted piece data: {exc}") from exc

    if not isinstance(raw_matrix, list) or not all(isinstance(r, list) for r in raw_matrix):
        raise exceptions.StorageError("Invalid piece matrix in save file")

    target_matrix = tuple(tuple(cell for cell in row) for row in raw_matrix)
    for _ in range(4):
        if piece.matrix == target_matrix:
            return piece
        piece.rotate(clockwise=True)

    raise exceptions.StorageError("Piece matrix does not match any valid rotation")


def serialize_session(engine: GameEngine) -> dict[str, Any] | None:
    if (
        engine.state not in (GameState.PLAYING, GameState.PAUSED)
        or engine.current_piece is None
        or engine.next_piece is None
    ):
        return None

    return {
        "score": engine.score,
        "lines_cleared": engine.lines_cleared,
        "level": engine.level,
        "grid": [
            [cell.value if cell is not None else None for cell in row]
            for row in engine.board.grid
        ],
        "current_piece": _serialize_piece(engine.current_piece),
        "next_piece": _serialize_piece(engine.next_piece),
    }


def _deserialize_settings(raw_settings: Any) -> dict[str, Any]:
    if not isinstance(raw_settings, dict):
        raise exceptions.StorageError("Invalid settings section in save file")

    theme_key = raw_settings.get("theme_key")
    lang = raw_settings.get("lang")
    ui_scale_key = raw_settings.get("ui_scale_key")
    is_fullscreen = raw_settings.get("is_fullscreen")
    raw_keybinds = raw_settings.get("keybinds")

    if theme_key not in THEMES:
        raise exceptions.StorageError(f"Unknown theme in save file: {theme_key}")
    if lang not in LANGUAGES:
        raise exceptions.StorageError(f"Unknown language in save file: {lang}")
    if ui_scale_key not in UI_SCALES:
        raise exceptions.StorageError(f"Unknown UI scale in save file: {ui_scale_key}")
    if not isinstance(is_fullscreen, bool):
        raise exceptions.StorageError("Invalid fullscreen flag in save file")
    if not isinstance(raw_keybinds, dict):
        raise exceptions.StorageError("Invalid keybinds section in save file")

    keybinds: dict[str, str] = {}
    for action in DEFAULT_KEYBINDS:
        key_name = raw_keybinds.get(action)
        if not isinstance(key_name, str) or not key_name.startswith("K_"):
            raise exceptions.StorageError(f"Invalid keybind for '{action}'")
        keybinds[action] = key_name

    return {
        "theme_key": theme_key,
        "lang": lang,
        "ui_scale_key": ui_scale_key,
        "is_fullscreen": is_fullscreen,
        "keybinds": keybinds,
    }


def _deserialize_session(raw_session: Any) -> dict[str, Any] | None:
    if raw_session is None:
        return None
    if not isinstance(raw_session, dict):
        raise exceptions.StorageError("Invalid session section in save file")

    try:
        raw_grid = raw_session["grid"]
        if not isinstance(raw_grid, list):
            raise exceptions.StorageError("Invalid board grid in save file")

        parsed_grid: list[list[TetrominoType | None]] = []
        for row in raw_grid:
            if not isinstance(row, list):
                raise exceptions.StorageError("Invalid board row in save file")
            parsed_grid.append(
                [None if cell is None else TetrominoType(cell) for cell in row]
            )

        board = Board.from_grid(parsed_grid)
        current_piece = _deserialize_piece(raw_session["current_piece"])
        next_piece = _deserialize_piece(raw_session["next_piece"])
        score = raw_session["score"]
        lines_cleared = raw_session["lines_cleared"]
        level = raw_session["level"]
    except exceptions.StorageError:
        raise
    except (KeyError, ValueError, TypeError, exceptions.InvalidConfigError) as exc:
        raise exceptions.StorageError(f"Corrupted session data: {exc}") from exc

    if not (_is_int(score) and _is_int(lines_cleared) and _is_int(level)):
        raise exceptions.StorageError("Session stats must be integers")
    if score < 0 or lines_cleared < 0 or level < 1:
        raise exceptions.StorageError("Invalid session stats values")

    return {
        "board": board,
        "current_piece": current_piece,
        "next_piece": next_piece,
        "score": score,
        "lines_cleared": lines_cleared,
        "level": level,
    }


def load_game_data(filepath: Path = DEFAULT_SAVE_PATH) -> dict[str, Any]:
    try:
        with open(filepath, "r", encoding="utf-8") as file:
            raw_data = json.load(file)
    except FileNotFoundError:
        return create_default_data()
    except json.JSONDecodeError as exc:
        raise exceptions.StorageError("Save file corrupted (invalid JSON)") from exc
    except OSError as exc:
        raise exceptions.StorageError(f"Cannot read save file: {exc}") from exc

    if not isinstance(raw_data, dict):
        raise exceptions.StorageError("Save file root must be a JSON object")

    high_score = raw_data.get("high_score")
    if not _is_int(high_score) or high_score < 0:
        raise exceptions.StorageError("Invalid high_score value in save file")

    return {
        "settings": _deserialize_settings(raw_data.get("settings")),
        "high_score": high_score,
        "session": _deserialize_session(raw_data.get("session")),
    }


def save_game_data(
    settings: dict[str, Any],
    high_score: int,
    engine: GameEngine,
    filepath: Path = DEFAULT_SAVE_PATH,
) -> None:
    payload = {
        "settings": settings,
        "high_score": high_score,
        "session": serialize_session(engine),
    }
    try:
        with open(filepath, "w", encoding="utf-8") as file:
            json.dump(payload, file, ensure_ascii=False, indent=4)
    except OSError as exc:
        raise exceptions.StorageError(f"Cannot write save file: {exc}") from exc