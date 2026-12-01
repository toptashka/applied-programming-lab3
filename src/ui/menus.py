from dataclasses import dataclass
import random

import pygame

from src.config import (
    AUTHOR_SIGNATURE,
    BASE_CANVAS_HEIGHT,
    BASE_CANVAS_WIDTH,
    MODERN_PIECE_COLORS,
    TETROMINO_SHAPES,
    TetrominoType,
)
from src.ui.canvas import UICanvas, hex_to_rgb, shade_rgb
from src.ui.game import format_key_label

BG_CELL_SIZE: int = 24
FOOTER_TOP_Y: int = BASE_CANVAS_HEIGHT - 64

CONTROL_ACTIONS: tuple[str, ...] = (
    "move_left",
    "move_right",
    "soft_drop",
    "rotate",
    "hard_drop",
    "pause",
)
SETTINGS_ITEMS: tuple[str, ...] = (
    "display",
    "ui_scale",
    "theme",
    "language",
    "controls",
    "back",
)


@dataclass
class _BgPiece:
    piece_type: TetrominoType
    matrix: tuple[tuple[int, ...], ...]
    x: float
    y: float
    speed: float


class MenuView:
    def __init__(self) -> None:
        self._bg_pieces: list[_BgPiece] = self._init_bg_pieces()

    def _init_bg_pieces(self) -> list[_BgPiece]:
        presets = [
            (TetrominoType.T_SHAPE, 34, 88, 22.0),
            (TetrominoType.LINE, 418, 120, 28.0),
            (TetrominoType.Z_SHAPE, 416, 292, 20.0),
            (TetrominoType.L_SHAPE, 46, 340, 25.0),
            (TetrominoType.SQUARE, 432, 468, 18.0),
            (TetrominoType.J_SHAPE, 74, 486, 24.0),
        ]
        return [
            _BgPiece(
                piece_type=ptype,
                matrix=TETROMINO_SHAPES[ptype],
                x=float(x),
                y=float(y),
                speed=speed,
            )
            for ptype, x, y, speed in presets
        ]

    def update_background(self, dt_ms: int) -> None:
        dt_sec = dt_ms / 1000.0
        for piece in self._bg_pieces:
            piece.y += piece.speed * dt_sec
            if piece.y > FOOTER_TOP_Y:
                piece.piece_type = random.choice(list(TetrominoType))
                piece.matrix = TETROMINO_SHAPES[piece.piece_type]
                piece_w = len(piece.matrix[0]) * BG_CELL_SIZE
                piece.x = float(random.randint(24, BASE_CANVAS_WIDTH - piece_w - 24))
                piece.y = float(20 - len(piece.matrix) * BG_CELL_SIZE - random.randint(10, 80))
                piece.speed = random.uniform(18.0, 32.0)

    def _draw_bg_pieces(self, canvas: UICanvas, theme: dict[str, object]) -> None:
        is_modern = theme["style"] == "modern"
        bg_rgb = canvas.color(theme, "bg")
        muted_rgb = canvas.color(theme, "muted")

        margin = 14 if is_modern else 20
        clip_rect = pygame.Rect(
            margin,
            margin,
            BASE_CANVAS_WIDTH - margin * 2,
            FOOTER_TOP_Y - margin,
        )
        canvas.surface.set_clip(clip_rect)
        try:
            for piece in self._bg_pieces:
                if is_modern:
                    base_rgb = shade_rgb(hex_to_rgb(MODERN_PIECE_COLORS[piece.piece_type]), -0.68)
                else:
                    base_rgb = muted_rgb

                for r, row in enumerate(piece.matrix):
                    for c, cell in enumerate(row):
                        if cell != 1:
                            continue
                        px = int(piece.x) + c * BG_CELL_SIZE
                        py = int(piece.y) + r * BG_CELL_SIZE
                        if is_modern:
                            canvas.draw_bevel_cell(px, py, BG_CELL_SIZE, base_rgb)
                        else:
                            canvas.draw_retro_cell(px, py, BG_CELL_SIZE, bg_rgb, base_rgb)
        finally:
            canvas.surface.set_clip(None)

    def draw_main_menu(
        self,
        canvas: UICanvas,
        theme_key: str,
        lang: str,
        high_score: int,
        selected_index: int,
    ) -> dict[str, pygame.Rect]:
        theme = canvas.get_theme(theme_key)
        style = str(theme["style"])
        is_modern = style == "modern"

        bg = canvas.color(theme, "bg")
        surface_col = canvas.color(theme, "surface")
        secondary = canvas.color(theme, "secondary")
        muted = canvas.color(theme, "muted")
        ink = canvas.color(theme, "ink")

        canvas.surface.fill(bg)
        self._draw_bg_pieces(canvas, theme)
        canvas.draw_screen_border(theme)

        hitboxes: dict[str, pygame.Rect] = {}

        # Верхняя строка: кликабельная плашка языка [EN/RU] и рекорд
        lang_rect = pygame.Rect(32, 32, 72, 32)
        pygame.draw.rect(canvas.surface, surface_col, lang_rect)
        pygame.draw.rect(canvas.surface, muted if is_modern else ink, lang_rect, width=2)
        canvas.draw_text(lang.upper(), lang_rect, style, 14, ink)
        hitboxes["lang_badge"] = lang_rect

        hi_rect = pygame.Rect(BASE_CANVAS_WIDTH - 232, 32, 200, 32)
        canvas.draw_text(f"HI: {high_score:06d}", hi_rect, style, 14, secondary, align="right")

        # Заголовок TETRIS с плотной подложкой поверх фоновых фигур
        title_rect = pygame.Rect((BASE_CANVAS_WIDTH - 360) // 2, 122, 360, 104)
        shadow_col = (0, 0, 0) if is_modern else secondary
        pygame.draw.rect(canvas.surface, shadow_col, title_rect.move(6, 6))
        pygame.draw.rect(canvas.surface, surface_col, title_rect)
        pygame.draw.rect(canvas.surface, muted if is_modern else ink, title_rect, width=2 if is_modern else 4)
        if not is_modern:
            pygame.draw.rect(canvas.surface, secondary, title_rect.inflate(-12, -12), width=2)

        canvas.draw_text(
            "TETRIS",
            pygame.Rect(title_rect.x, title_rect.y + 12, title_rect.w, 54),
            style,
            44,
            ink,
        )
        canvas.draw_text(
            AUTHOR_SIGNATURE,
            pygame.Rect(title_rect.x, title_rect.y + 70, title_rect.w, 22),
            style,
            12,
            secondary,
        )

        # Основные кнопки меню
        actions = ["play", "settings", "exit"]
        btn_x = (BASE_CANVAS_WIDTH - 264) // 2
        for idx, action in enumerate(actions):
            btn_rect = pygame.Rect(btn_x, 286 + idx * 76, 264, 54)
            hitboxes[action] = canvas.draw_button(
                btn_rect,
                canvas.t(lang, action),
                theme,
                selected=(idx == selected_index),
                font_size=20,
            )

        canvas.draw_footer(canvas.t(lang, "hint_menu"), theme)
        return hitboxes

    def draw_play_popup(
        self,
        canvas: UICanvas,
        theme_key: str,
        lang: str,
        selected_index: int,
        saved_level: int,
        saved_score: int,
    ) -> dict[str, pygame.Rect]:
        theme = canvas.get_theme(theme_key)
        style = str(theme["style"])
        secondary = canvas.color(theme, "secondary")

        canvas.draw_dim_overlay(theme, alpha=135)
        modal = pygame.Rect(110, 134, 320, 372)
        canvas.draw_modal_box(modal, canvas.t(lang, "start_game"), theme)

        hitboxes: dict[str, pygame.Rect] = {}
        hitboxes["continue"] = canvas.draw_button(
            pygame.Rect(150, 214, 240, 46),
            canvas.t(lang, "continue"),
            theme,
            selected=(selected_index == 0),
            font_size=17,
        )

        summary = f"LVL {saved_level:02d}  |  {saved_score:06d}"
        canvas.draw_text(summary, pygame.Rect(130, 268, 280, 24), style, 13, secondary)

        hitboxes["new_game"] = canvas.draw_button(
            pygame.Rect(150, 304, 240, 46),
            canvas.t(lang, "new_game"),
            theme,
            selected=(selected_index == 1),
            font_size=17,
        )
        hitboxes["back"] = canvas.draw_button(
            pygame.Rect(150, 370, 240, 46),
            canvas.t(lang, "back"),
            theme,
            selected=(selected_index == 2),
            font_size=17,
        )
        return hitboxes

    def draw_settings(
        self,
        canvas: UICanvas,
        theme_key: str,
        lang: str,
        ui_scale_key: str,
        is_fullscreen: bool,
        selected_index: int,
    ) -> dict[str, pygame.Rect]:
        theme = canvas.get_theme(theme_key)
        style = str(theme["style"])
        is_modern = style == "modern"

        canvas.draw_screen_frame(theme)
        canvas.draw_header(canvas.t(lang, "settings"), theme)

        rows = [
            (
                "display",
                canvas.t(lang, "display"),
                f"< {canvas.t(lang, 'fullscreen' if is_fullscreen else 'windowed')} >",
            ),
            (
                "ui_scale",
                canvas.t(lang, "ui_scale"),
                f"< {canvas.t(lang, f'scale_{ui_scale_key}')} >",
            ),
            (
                "theme",
                canvas.t(lang, "theme"),
                f"< {canvas.t(lang, f'theme_{theme_key}')} >",
            ),
            (
                "language",
                canvas.t(lang, "language"),
                f"< {canvas.t(lang, 'lang_name')} >",
            ),
            (
                "controls",
                canvas.t(lang, "controls"),
                f"{canvas.t(lang, 'configure')} >",
            ),
        ]

        hitboxes: dict[str, pygame.Rect] = {}
        for idx, (action, label, value_text) in enumerate(rows):
            row_rect = pygame.Rect(32, 114 + idx * 62, BASE_CANVAS_WIDTH - 64, 48)
            selected = idx == selected_index
            self._draw_option_row(canvas, row_rect, label, value_text, theme, selected, is_modern)
            hitboxes[action] = row_rect

        back_rect = pygame.Rect((BASE_CANVAS_WIDTH - 220) // 2, 468, 220, 46)
        hitboxes["back"] = canvas.draw_button(
            back_rect,
            canvas.t(lang, "back"),
            theme,
            selected=(selected_index == len(rows)),
            font_size=18,
        )

        canvas.draw_footer(canvas.t(lang, "hint_settings"), theme)
        return hitboxes

    def draw_controls(
        self,
        canvas: UICanvas,
        theme_key: str,
        lang: str,
        keybinds: dict[str, str],
        selected_index: int,
        rebinding_action: str | None,
    ) -> dict[str, pygame.Rect]:
        theme = canvas.get_theme(theme_key)
        is_modern = theme["style"] == "modern"

        canvas.draw_screen_frame(theme)
        canvas.draw_header(canvas.t(lang, "controls"), theme)

        hitboxes: dict[str, pygame.Rect] = {}
        for idx, action in enumerate(CONTROL_ACTIONS):
            row_rect = pygame.Rect(32, 108 + idx * 52, BASE_CANVAS_WIDTH - 64, 42)
            selected = idx == selected_index
            is_waiting = rebinding_action == action
            if is_waiting:
                value_text = f"[{canvas.t(lang, 'press_key')}]"
            else:
                value_text = f"[{format_key_label(keybinds.get(action, ''))}]"

            self._draw_option_row(
                canvas,
                row_rect,
                canvas.t(lang, action),
                value_text,
                theme,
                selected=(selected or is_waiting),
                is_modern=is_modern,
                font_size=15,
            )
            hitboxes[action] = row_rect

        reset_rect = pygame.Rect(32, 468, 232, 46)
        hitboxes["reset_defaults"] = canvas.draw_button(
            reset_rect,
            canvas.t(lang, "reset_defaults"),
            theme,
            selected=(selected_index == len(CONTROL_ACTIONS)),
            font_size=14,
        )

        back_rect = pygame.Rect(276, 468, 232, 46)
        hitboxes["back"] = canvas.draw_button(
            back_rect,
            canvas.t(lang, "back"),
            theme,
            selected=(selected_index == len(CONTROL_ACTIONS) + 1),
            font_size=16,
        )

        canvas.draw_footer(canvas.t(lang, "hint_controls"), theme)
        return hitboxes

    def _draw_option_row(
        self,
        canvas: UICanvas,
        rect: pygame.Rect,
        label: str,
        value_text: str,
        theme: dict[str, object],
        selected: bool,
        is_modern: bool,
        font_size: int = 16,
    ) -> None:
        style = str(theme["style"])
        fill = canvas.color(theme, "accent" if selected else "surface")
        border = canvas.color(theme, "accent" if selected else ("muted" if is_modern else "ink"))
        left_color = canvas.color(theme, "accent_ink" if selected else "secondary")
        right_color = canvas.color(theme, "accent_ink" if selected else "ink")

        if selected:
            shadow = (0, 0, 0) if is_modern else canvas.color(theme, "secondary")
            pygame.draw.rect(canvas.surface, shadow, rect.move(4, 4))

        pygame.draw.rect(canvas.surface, fill, rect)
        pygame.draw.rect(canvas.surface, border, rect, width=2)

        prefix = "> " if selected else "  "
        canvas.draw_text(
            f"{prefix}{label}",
            pygame.Rect(rect.x + 12, rect.y, 210, rect.h),
            style,
            font_size,
            left_color,
            align="left",
        )
        canvas.draw_text(
            value_text,
            pygame.Rect(rect.x + 224, rect.y, rect.w - 238, rect.h),
            style,
            font_size,
            right_color,
            align="right",
        )