import pygame

from src import exceptions
from src.config import (
    BASE_CANVAS_HEIGHT,
    BASE_CANVAS_WIDTH,
    DEFAULT_KEYBINDS,
    LANGUAGES,
    THEMES,
    UI_SCALES,
    GameState,
)
from src.engine import GameEngine
from src.ui.canvas import UICanvas
from src.ui.game import GameView

HOLD_INITIAL_DELAY_MS: int = 170
HOLD_REPEAT_INTERVAL_MS: int = 55
ERROR_BANNER_DURATION_MS: int = 3500
BOARD_SHAKE_DURATION_MS: int = 120
LINE_CLEAR_FLASH_MS: int = 280


class TetrisApp:
    def __init__(self) -> None:
        pygame.init()
        self._theme_key: str = "classic_lcd"
        self._lang: str = "en"
        self._ui_scale_key: str = "medium"
        self._is_fullscreen: bool = False
        self._keybinds: dict[str, str] = dict(DEFAULT_KEYBINDS)

        self._screen: pygame.Surface = self._create_window()
        pygame.display.set_caption("TETRIS")
        self._clock = pygame.time.Clock()

        self._engine = GameEngine()
        self._canvas = UICanvas()
        self._game_view = GameView()

        self._running: bool = True
        self._fall_timer_ms: int = 0
        self._overlay_index: int = 0
        self._hitboxes: dict[str, pygame.Rect] = {}
        self._hold_timers: dict[str, int] = {
            "move_left": 0,
            "move_right": 0,
            "soft_drop": 0,
        }
        self._shake_timer_ms: int = 0
        self._shake_amp_x: int = 0
        self._shake_amp_y: int = 0
        self._clear_flash_rows: tuple[int, ...] = ()
        self._clear_flash_timer_ms: int = 0
        self._error_message: str | None = None
        self._error_timer_ms: int = 0

    def run(self) -> None:
        try:
            self._engine.start()
        except exceptions.TetrisError as exc:
            self._show_error(str(exc))

        while self._running:
            dt = self._clock.tick(60)
            try:
                self._handle_events()
                self._update(dt)
                self._render()
            except exceptions.TetrisError as exc:
                self._show_error(str(exc))

        pygame.quit()

    def _create_window(self) -> pygame.Surface:
        if self._is_fullscreen:
            return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        scale = UI_SCALES.get(self._ui_scale_key, 1.0)
        width = round(BASE_CANVAS_WIDTH * scale)
        height = round(BASE_CANVAS_HEIGHT * scale)
        return pygame.display.set_mode((width, height), pygame.RESIZABLE)

    def _toggle_fullscreen(self) -> None:
        self._is_fullscreen = not self._is_fullscreen
        self._screen = self._create_window()

    def _cycle_theme(self) -> None:
        keys = list(THEMES.keys())
        self._theme_key = keys[(keys.index(self._theme_key) + 1) % len(keys)]

    def _cycle_language(self) -> None:
        self._lang = LANGUAGES[(LANGUAGES.index(self._lang) + 1) % len(LANGUAGES)]

    def _show_error(self, message: str) -> None:
        self._error_message = message
        self._error_timer_ms = ERROR_BANNER_DURATION_MS

    def _reset_visual_effects(self) -> None:
        self._shake_timer_ms = 0
        self._shake_amp_x = 0
        self._shake_amp_y = 0
        self._clear_flash_rows = ()
        self._clear_flash_timer_ms = 0

    def _trigger_board_shake(self, dx: int, dy: int) -> None:
        self._shake_timer_ms = BOARD_SHAKE_DURATION_MS
        self._shake_amp_x = dx
        self._shake_amp_y = dy

    def _trigger_line_clear_flash(self) -> None:
        rows = self._engine.board.last_cleared_rows
        if rows:
            self._clear_flash_rows = rows
            self._clear_flash_timer_ms = LINE_CLEAR_FLASH_MS

    def _get_board_offset(self) -> tuple[int, int]:
        if self._shake_timer_ms <= 0:
            return (0, 0)
        progress = self._shake_timer_ms / BOARD_SHAKE_DURATION_MS
        direction = 1.0 if progress > 0.45 else -0.4
        return (
            round(self._shake_amp_x * progress * direction),
            round(self._shake_amp_y * progress * direction),
        )

    def _get_key_code(self, action: str) -> int | None:
        key_name = self._keybinds.get(action, "")
        code = getattr(pygame, key_name, None)
        return code if isinstance(code, int) else None

    def _do_step_down(self) -> None:
        prev_lines = self._engine.lines_cleared
        prev_state = self._engine.state
        self._engine.step_down()
        if self._engine.lines_cleared > prev_lines:
            self._trigger_line_clear_flash()
        if prev_state == GameState.PLAYING and self._engine.state == GameState.GAME_OVER:
            self._overlay_index = 0

    def _do_hard_drop(self) -> None:
        prev_lines = self._engine.lines_cleared
        prev_state = self._engine.state
        dropped = self._engine.hard_drop()
        self._fall_timer_ms = 0
        if dropped > 0:
            self._trigger_board_shake(0, 4)
        if self._engine.lines_cleared > prev_lines:
            self._trigger_line_clear_flash()
        if prev_state == GameState.PLAYING and self._engine.state == GameState.GAME_OVER:
            self._overlay_index = 0

    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._running = False
                return
            if event.type == pygame.KEYDOWN:
                self._handle_keydown(event.key)
            elif event.type == pygame.MOUSEMOTION:
                self._handle_mouse_motion(event.pos)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self._handle_mouse_click(event.pos)

    def _handle_keydown(self, key: int) -> None:
        # Временные горячие клавиши для проверки тем, языка и экрана до подключения menus.py
        if key == pygame.K_t:
            self._cycle_theme()
            return
        if key == pygame.K_l:
            self._cycle_language()
            return
        if key == pygame.K_F11:
            self._toggle_fullscreen()
            return

        state = self._engine.state
        if state == GameState.PLAYING:
            self._handle_playing_key(key)
        elif state in (GameState.PAUSED, GameState.GAME_OVER):
            self._handle_overlay_key(key)

    def _handle_playing_key(self, key: int) -> None:
        if key in (pygame.K_ESCAPE, self._get_key_code("pause")):
            self._engine.pause()
            self._overlay_index = 0
            return

        if key == self._get_key_code("move_left"):
            if not self._engine.move_left():
                self._trigger_board_shake(-4, 0)
            self._hold_timers["move_left"] = 0
        elif key == self._get_key_code("move_right"):
            if not self._engine.move_right():
                self._trigger_board_shake(4, 0)
            self._hold_timers["move_right"] = 0
        elif key == self._get_key_code("soft_drop"):
            self._do_step_down()
            self._fall_timer_ms = 0
            self._hold_timers["soft_drop"] = 0
        elif key == self._get_key_code("rotate"):
            if not self._engine.rotate(clockwise=True):
                self._trigger_board_shake(3, 0)
        elif key == self._get_key_code("hard_drop"):
            self._do_hard_drop()

    def _get_overlay_actions(self) -> list[str]:
        if self._engine.state == GameState.PAUSED:
            return ["resume", "restart", "settings", "main_menu"]
        if self._engine.state == GameState.GAME_OVER:
            return ["play_again", "main_menu"]
        return []

    def _handle_overlay_key(self, key: int) -> None:
        actions = self._get_overlay_actions()
        if not actions:
            return

        if self._engine.state == GameState.PAUSED and key in (
            pygame.K_ESCAPE,
            self._get_key_code("pause"),
        ):
            self._engine.resume()
            return

        if key == pygame.K_UP:
            self._overlay_index = (self._overlay_index - 1) % len(actions)
        elif key == pygame.K_DOWN:
            self._overlay_index = (self._overlay_index + 1) % len(actions)
        elif key == pygame.K_RETURN:
            self._execute_overlay_action(actions[self._overlay_index])

    def _handle_mouse_motion(self, pos: tuple[int, int]) -> None:
        if not self._hitboxes:
            return
        canvas_pos = self._canvas.screen_to_canvas(
            pos, self._screen.get_size(), self._ui_scale_key, self._is_fullscreen
        )
        if canvas_pos is None:
            return

        actions = self._get_overlay_actions()
        for idx, action in enumerate(actions):
            rect = self._hitboxes.get(action)
            if rect is not None and rect.collidepoint(canvas_pos):
                self._overlay_index = idx
                return

    def _handle_mouse_click(self, pos: tuple[int, int]) -> None:
        if not self._hitboxes:
            return
        canvas_pos = self._canvas.screen_to_canvas(
            pos, self._screen.get_size(), self._ui_scale_key, self._is_fullscreen
        )
        if canvas_pos is None:
            return

        for action, rect in self._hitboxes.items():
            if rect.collidepoint(canvas_pos):
                self._execute_overlay_action(action)
                return

    def _execute_overlay_action(self, action: str) -> None:
        if action == "resume":
            self._engine.resume()
        elif action in ("restart", "play_again"):
            self._engine.restart()
            self._fall_timer_ms = 0
            self._reset_visual_effects()
        elif action == "settings":
            self._show_error("Settings screen will be added in Step 4")
        elif action == "main_menu":
            # В Шаге 4 здесь откроется Главное меню из src/ui/menus.py
            self._engine.return_to_menu()
            self._engine.start()
            self._fall_timer_ms = 0
            self._reset_visual_effects()

    def _update(self, dt: int) -> None:
        if self._error_timer_ms > 0:
            self._error_timer_ms = max(0, self._error_timer_ms - dt)
            if self._error_timer_ms == 0:
                self._error_message = None

        if self._shake_timer_ms > 0:
            self._shake_timer_ms = max(0, self._shake_timer_ms - dt)

        if self._clear_flash_timer_ms > 0:
            self._clear_flash_timer_ms = max(0, self._clear_flash_timer_ms - dt)
            if self._clear_flash_timer_ms == 0:
                self._clear_flash_rows = ()

        if self._engine.state != GameState.PLAYING:
            return

        self._update_held_keys(dt)

        self._fall_timer_ms += dt
        if self._fall_timer_ms >= self._engine.fall_interval_ms:
            self._fall_timer_ms -= self._engine.fall_interval_ms
            self._do_step_down()

    def _update_held_keys(self, dt: int) -> None:
        pressed = pygame.key.get_pressed()
        actions = {
            "move_left": self._engine.move_left,
            "move_right": self._engine.move_right,
            "soft_drop": self._do_step_down,
        }
        for action, handler in actions.items():
            key_code = self._get_key_code(action)
            if key_code is not None and pressed[key_code]:
                self._hold_timers[action] += dt
                if self._hold_timers[action] >= HOLD_INITIAL_DELAY_MS:
                    self._hold_timers[action] -= HOLD_REPEAT_INTERVAL_MS
                    handler()
                    if action == "soft_drop":
                        self._fall_timer_ms = 0
            else:
                self._hold_timers[action] = 0

    def _render(self) -> None:
        self._hitboxes = {}
        flash_progress = (
            self._clear_flash_timer_ms / LINE_CLEAR_FLASH_MS
            if self._clear_flash_timer_ms > 0
            else 0.0
        )
        self._game_view.draw_game(
            self._canvas,
            self._engine,
            self._theme_key,
            self._lang,
            self._keybinds,
            board_offset=self._get_board_offset(),
            clear_flash_rows=self._clear_flash_rows,
            clear_flash_progress=flash_progress,
        )

        if self._engine.state == GameState.PAUSED:
            self._hitboxes = self._game_view.draw_pause_overlay(
                self._canvas, self._theme_key, self._lang, self._overlay_index
            )
        elif self._engine.state == GameState.GAME_OVER:
            self._hitboxes = self._game_view.draw_game_over_overlay(
                self._canvas, self._engine, self._theme_key, self._lang, self._overlay_index
            )

        if self._error_message is not None:
            self._canvas.draw_error_banner(self._error_message, self._theme_key)

        self._canvas.present(
            self._screen, self._theme_key, self._ui_scale_key, self._is_fullscreen
        )
        pygame.display.flip()