import pygame

from src.config import BASE_CANVAS_HEIGHT, BASE_CANVAS_WIDTH, TetrominoType
from src.engine import GameEngine
from src.ui.canvas import UICanvas

BOARD_X: int = 32
BOARD_Y: int = 40
CELL_SIZE: int = 28

PANEL_X: int = 332
PANEL_W: int = 176

SHORT_KEY_NAMES: dict[str, str] = {
    "K_LEFT": "LEFT",
    "K_RIGHT": "RIGHT",
    "K_UP": "UP",
    "K_DOWN": "DOWN",
    "K_SPACE": "SPACE",
    "K_ESCAPE": "ESC",
    "K_RETURN": "ENTER",
}


def format_key_label(key_const: str) -> str:
    if key_const in SHORT_KEY_NAMES:
        return SHORT_KEY_NAMES[key_const]
    key_code = getattr(pygame, key_const, None)
    if isinstance(key_code, int):
        return pygame.key.name(key_code).upper()[:5]
    return key_const.replace("K_", "").upper()[:5]


class GameView:
    def draw_game(
        self,
        canvas: UICanvas,
        engine: GameEngine,
        theme_key: str,
        lang: str,
        keybinds: dict[str, str],
        board_offset: tuple[int, int] = (0, 0),
        clear_flash_rows: tuple[int, ...] = (),
        clear_flash_progress: float = 0.0,
    ) -> None:
        theme = canvas.get_theme(theme_key)
        canvas.draw_screen_frame(theme)
        self._draw_board(
            canvas,
            engine,
            theme,
            board_offset,
            clear_flash_rows,
            clear_flash_progress,
        )
        self._draw_sidebar(canvas, engine, theme, lang, keybinds)

    def draw_pause_overlay(
        self,
        canvas: UICanvas,
        theme_key: str,
        lang: str,
        selected_index: int,
    ) -> dict[str, pygame.Rect]:
        theme = canvas.get_theme(theme_key)
        canvas.draw_dim_overlay(theme, alpha=130)

        modal = pygame.Rect(110, 146, 320, 348)
        canvas.draw_modal_box(modal, canvas.t(lang, "paused"), theme)

        actions = ["resume", "restart", "settings", "main_menu"]
        hitboxes: dict[str, pygame.Rect] = {}
        for idx, action in enumerate(actions):
            btn_rect = pygame.Rect(150, 228 + idx * 58, 240, 44)
            hitboxes[action] = canvas.draw_button(
                btn_rect,
                canvas.t(lang, action),
                theme,
                selected=(idx == selected_index),
                font_size=18,
            )
        return hitboxes

    def draw_countdown_overlay(
        self,
        canvas: UICanvas,
        theme_key: str,
        text: str,
    ) -> None:
        theme = canvas.get_theme(theme_key)
        style = str(theme["style"])
        bg = canvas.color(theme, "bg")
        ink = canvas.color(theme, "ink")

        if sum(bg) > sum(ink):
            text_color, shadow_color = bg, ink
        else:
            text_color, shadow_color = ink, bg

        overlay = pygame.Surface((BASE_CANVAS_WIDTH - 40, BASE_CANVAS_HEIGHT - 40), pygame.SRCALPHA)
        overlay.fill((shadow_color[0], shadow_color[1], shadow_color[2], 145))
        canvas.surface.blit(overlay, (20, 20))

        font_size = 84 if len(text) == 1 else 54
        center_rect = pygame.Rect(0, (BASE_CANVAS_HEIGHT - 120) // 2, BASE_CANVAS_WIDTH, 120)

        for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3), (4, 4)):
            canvas.draw_text(text, center_rect.move(dx, dy), style, font_size, shadow_color)

        canvas.draw_text(text, center_rect, style, font_size, text_color)

    def draw_game_over_overlay(
        self,
        canvas: UICanvas,
        engine: GameEngine,
        theme_key: str,
        lang: str,
        selected_index: int,
    ) -> dict[str, pygame.Rect]:
        theme = canvas.get_theme(theme_key)
        canvas.draw_dim_overlay(theme, alpha=145)

        modal = pygame.Rect(100, 134, 340, 372)
        canvas.draw_modal_box(modal, canvas.t(lang, "game_over"), theme)

        style = str(theme["style"])
        ink = canvas.color(theme, "ink")
        secondary = canvas.color(theme, "secondary")

        stats = [
            (canvas.t(lang, "score"), f"{engine.score:06d}"),
            (canvas.t(lang, "level"), f"{engine.level:02d}"),
            (canvas.t(lang, "lines"), f"{engine.lines_cleared:03d}"),
        ]
        for idx, (label, value) in enumerate(stats):
            row_y = 212 + idx * 32
            canvas.draw_text(label, pygame.Rect(130, row_y, 130, 26), style, 15, secondary, align="left")
            canvas.draw_text(value, pygame.Rect(260, row_y, 150, 26), style, 16, ink, align="right")

        pygame.draw.rect(canvas.surface, secondary, pygame.Rect(124, 314, 292, 2))

        actions = ["play_again", "main_menu"]
        hitboxes: dict[str, pygame.Rect] = {}
        for idx, action in enumerate(actions):
            btn_rect = pygame.Rect(145, 336 + idx * 62, 250, 48)
            hitboxes[action] = canvas.draw_button(
                btn_rect,
                canvas.t(lang, action),
                theme,
                selected=(idx == selected_index),
                font_size=18,
            )
        return hitboxes

    def _draw_board(
        self,
        canvas: UICanvas,
        engine: GameEngine,
        theme: dict[str, object],
        board_offset: tuple[int, int],
        clear_flash_rows: tuple[int, ...],
        clear_flash_progress: float,
    ) -> None:
        ox, oy = board_offset
        bx = BOARD_X + ox
        by = BOARD_Y + oy

        board = engine.board
        board_w = board.width * CELL_SIZE
        board_h = board.height * CELL_SIZE
        board_rect = pygame.Rect(bx, by, board_w, board_h)

        is_modern = theme["style"] == "modern"
        board_bg = canvas.color(theme, "board_bg")
        muted = canvas.color(theme, "muted")
        border_color = muted if is_modern else canvas.color(theme, "ink")

        pygame.draw.rect(canvas.surface, board_bg, board_rect)
        pygame.draw.rect(canvas.surface, border_color, board_rect.inflate(6, 6), width=2 if is_modern else 3)

        grid = board.grid
        for r in range(board.height):
            for c in range(board.width):
                px = bx + c * CELL_SIZE + 1
                py = by + r * CELL_SIZE + 1
                cell = grid[r][c]
                if cell is not None:
                    canvas.draw_cell(px, py, CELL_SIZE, theme, cell)
                elif is_modern:
                    pygame.draw.rect(
                        canvas.surface,
                        (34, 34, 34),
                        pygame.Rect(px, py, CELL_SIZE - 2, CELL_SIZE - 2),
                        width=1,
                    )
                else:
                    dot_x = px + (CELL_SIZE - 2) // 2 - 1
                    dot_y = py + (CELL_SIZE - 2) // 2 - 1
                    pygame.draw.rect(canvas.surface, muted, pygame.Rect(dot_x, dot_y, 2, 2))

        piece = engine.current_piece
        if piece is not None:
            for r, c in piece.get_cells():
                if 0 <= r < board.height and 0 <= c < board.width:
                    px = bx + c * CELL_SIZE + 1
                    py = by + r * CELL_SIZE + 1
                    canvas.draw_cell(px, py, CELL_SIZE, theme, piece.piece_type)

        if clear_flash_rows and clear_flash_progress > 0:
            self._draw_clear_flash(
                canvas, bx, by, board_w, theme, clear_flash_rows, clear_flash_progress
            )

    def _draw_clear_flash(
        self,
        canvas: UICanvas,
        bx: int,
        by: int,
        board_w: int,
        theme: dict[str, object],
        rows: tuple[int, ...],
        progress: float,
    ) -> None:
        is_modern = theme["style"] == "modern"
        for r in rows:
            ry = by + r * CELL_SIZE
            if is_modern:
                flash = pygame.Surface((board_w, CELL_SIZE), pygame.SRCALPHA)
                alpha = max(0, min(220, round(220 * progress)))
                flash.fill((255, 255, 255, alpha))
                canvas.surface.blit(flash, (bx, ry))
                line_alpha = max(0, min(255, round(255 * progress)))
                center_line = pygame.Surface((board_w, 4), pygame.SRCALPHA)
                center_line.fill((255, 255, 255, line_alpha))
                canvas.surface.blit(center_line, (bx, ry + CELL_SIZE // 2 - 2))
            else:
                phase = int(progress * 6) % 2
                band_color = canvas.color(theme, "ink" if phase == 1 else "bg")
                stripe_color = canvas.color(theme, "bg" if phase == 1 else "ink")
                pygame.draw.rect(canvas.surface, band_color, pygame.Rect(bx, ry, board_w, CELL_SIZE))
                pygame.draw.rect(
                    canvas.surface,
                    stripe_color,
                    pygame.Rect(bx + 4, ry + CELL_SIZE // 2 - 2, board_w - 8, 4),
                )

    def _draw_sidebar(
        self,
        canvas: UICanvas,
        engine: GameEngine,
        theme: dict[str, object],
        lang: str,
        keybinds: dict[str, str],
    ) -> None:
        style = str(theme["style"])
        is_modern = style == "modern"
        surface_col = canvas.color(theme, "surface")
        border_col = canvas.color(theme, "muted" if is_modern else "ink")
        secondary = canvas.color(theme, "secondary")
        ink = canvas.color(theme, "ink")

        # Панель следующей фигуры (NEXT)
        next_box = pygame.Rect(PANEL_X, 40, PANEL_W, 136)
        pygame.draw.rect(canvas.surface, surface_col, next_box)
        pygame.draw.rect(canvas.surface, border_col, next_box, width=2)
        canvas.draw_text(canvas.t(lang, "next"), pygame.Rect(PANEL_X, 46, PANEL_W, 24), style, 15, secondary)
        pygame.draw.rect(canvas.surface, secondary, pygame.Rect(PANEL_X + 12, 74, PANEL_W - 24, 2))

        if engine.next_piece is not None:
            self._draw_next_preview(
                canvas,
                engine.next_piece.piece_type,
                engine.next_piece.matrix,
                pygame.Rect(PANEL_X + 10, 80, PANEL_W - 20, 88),
                theme,
            )

        # Счёт (SCORE)
        score_box = pygame.Rect(PANEL_X, 190, PANEL_W, 68)
        pygame.draw.rect(canvas.surface, surface_col, score_box)
        pygame.draw.rect(canvas.surface, border_col, score_box, width=2)
        canvas.draw_text(canvas.t(lang, "score"), pygame.Rect(PANEL_X, 198, PANEL_W, 20), style, 13, secondary)
        canvas.draw_text(f"{engine.score:06d}", pygame.Rect(PANEL_X, 222, PANEL_W, 30), style, 22, ink)

        # Уровень (LEVEL)
        level_box = pygame.Rect(PANEL_X, 270, PANEL_W, 52)
        pygame.draw.rect(canvas.surface, surface_col, level_box)
        pygame.draw.rect(canvas.surface, border_col, level_box, width=2)
        canvas.draw_text(canvas.t(lang, "level"), pygame.Rect(PANEL_X + 12, 270, 108, 52), style, 14, secondary, align="left")
        canvas.draw_text(f"{engine.level:02d}", pygame.Rect(PANEL_X + 116, 270, 48, 52), style, 16, ink, align="right")

        # Линии (LINES)
        lines_box = pygame.Rect(PANEL_X, 334, PANEL_W, 52)
        pygame.draw.rect(canvas.surface, surface_col, lines_box)
        pygame.draw.rect(canvas.surface, border_col, lines_box, width=2)
        canvas.draw_text(canvas.t(lang, "lines"), pygame.Rect(PANEL_X + 12, 334, 108, 52), style, 14, secondary, align="left")
        canvas.draw_text(f"{engine.lines_cleared:03d}", pygame.Rect(PANEL_X + 116, 334, 48, 52), style, 16, ink, align="right")

        # Подсказка по клавишам
        pygame.draw.rect(canvas.surface, secondary, pygame.Rect(PANEL_X, 402, PANEL_W, 2))
        actions = ["move_left", "move_right", "rotate", "soft_drop", "hard_drop", "pause"]
        for idx, action in enumerate(actions):
            row_y = 414 + idx * 30
            raw_label = format_key_label(keybinds.get(action, ""))
            if action == "pause" and raw_label != "ESC" and len(raw_label) <= 2:
                key_text = f"[{raw_label}/ESC]"
            else:
                key_text = f"[{raw_label}]"
            canvas.draw_text(key_text, pygame.Rect(PANEL_X, row_y, 76, 24), style, 11, ink, align="left")
            canvas.draw_text(
                canvas.t(lang, action),
                pygame.Rect(PANEL_X + 76, row_y, PANEL_W - 76, 24),
                style,
                11,
                secondary,
                align="right",
            )

    def _draw_next_preview(
        self,
        canvas: UICanvas,
        piece_type: TetrominoType,
        matrix: tuple[tuple[int, ...], ...],
        area: pygame.Rect,
        theme: dict[str, object],
    ) -> None:
        filled = [
            (r, c)
            for r, row in enumerate(matrix)
            for c, cell in enumerate(row)
            if cell == 1
        ]
        if not filled:
            return

        min_r = min(r for r, _ in filled)
        max_r = max(r for r, _ in filled)
        min_c = min(c for _, c in filled)
        max_c = max(c for _, c in filled)

        preview_cell = 22
        shape_w = (max_c - min_c + 1) * preview_cell
        shape_h = (max_r - min_r + 1) * preview_cell
        start_x = area.x + (area.w - shape_w) // 2
        start_y = area.y + (area.h - shape_h) // 2

        bg_override = canvas.color(theme, "surface")
        for r, c in filled:
            px = start_x + (c - min_c) * preview_cell + 1
            py = start_y + (r - min_r) * preview_cell + 1
            canvas.draw_cell(px, py, preview_cell, theme, piece_type, bg_override=bg_override)