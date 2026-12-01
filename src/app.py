from enum import Enum

import pygame

from src import exceptions, storage
from src.config import (
    BASE_CANVAS_HEIGHT,
    BASE_CANVAS_WIDTH,
    DEFAULT_HIGH_SCORE,
    DEFAULT_KEYBINDS,
    LANGUAGES,
    THEMES,
    UI_SCALES,
    GameState,
)
from src.engine import GameEngine
from src.ui.canvas import UICanvas
from src.ui.game import GameView
from src.ui.menus import CONTROL_ACTIONS, SETTINGS_ITEMS, MenuView

HOLD_INITIAL_DELAY_MS: int = 170
HOLD_REPEAT_INTERVAL_MS: int = 55
ERROR_BANNER_DURATION_MS: int = 4000
BOARD_SHAKE_DURATION_MS: int = 120
LINE_CLEAR_FLASH_MS: int = 280
RESUME_COUNTDOWN_MS: int = 3500


class AppScreen(Enum):
    MAIN_MENU = "main_menu"
    PLAY_POPUP = "play_popup"
    SETTINGS = "settings"
    CONTROLS = "controls"
    GAME = "game"


def _build_key_name_map() -> dict[int, str]:
    mapping: dict[int, str] = {}
    for attr in dir(pygame):
        if attr.startswith("K_"):
            val = getattr(pygame, attr)
            if isinstance(val, int) and val not in mapping:
                mapping[val] = attr
    return mapping


KEY_CODE_TO_CONST: dict[int, str] = _build_key_name_map()


class TetrisApp:
    def __init__(self) -> None:
        pygame.init()
        self._theme_key: str = "classic_lcd"
        self._lang: str = "en"
        self._ui_scale_key: str = "medium"
        self._is_fullscreen: bool = False
        self._keybinds: dict[str, str] = dict(DEFAULT_KEYBINDS)
        self._high_score: int = DEFAULT_HIGH_SCORE

        self._error_message: str | None = None
        self._error_timer_ms: int = 0

        self._engine = GameEngine()
        self._load_saved_data()

        self._screen: pygame.Surface = self._create_window()
        pygame.display.set_caption("TETRIS")
        self._clock = pygame.time.Clock()

        self._canvas = UICanvas()
        self._game_view = GameView()
        self._menu_view = MenuView()

        self._running: bool = True
        self._current_screen: AppScreen = AppScreen.MAIN_MENU
        self._settings_return_screen: AppScreen = AppScreen.MAIN_MENU
        self._menu_index: int = 0
        self._rebinding_action: str | None = None

        self._fall_timer_ms: int = 0
        self._resume_countdown_ms: int = 0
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

    def run(self) -> None:
        while self._running:
            dt = self._clock.tick(60)
            try:
                self._handle_events()
                self._update(dt)
                self._render()
            except exceptions.TetrisError as exc:
                self._show_error(str(exc))

        self._save_on_exit()
        pygame.quit()

    def _load_saved_data(self) -> None:
        try:
            data = storage.load_game_data()
            settings = data["settings"]
            self._theme_key = settings["theme_key"]
            self._lang = settings["lang"]
            self._ui_scale_key = settings["ui_scale_key"]
            self._is_fullscreen = settings["is_fullscreen"]
            self._keybinds = dict(settings["keybinds"])
            self._high_score = data["high_score"]

            session = data["session"]
            if session is not None:
                self._engine.load_session(
                    board=session["board"],
                    current_piece=session["current_piece"],
                    next_piece=session["next_piece"],
                    score=session["score"],
                    lines_cleared=session["lines_cleared"],
                    level=session["level"],
                )
        except exceptions.TetrisError as exc:
            self._show_error(str(exc))

    def _save_data(self) -> None:
        settings = {
            "theme_key": self._theme_key,
            "lang": self._lang,
            "ui_scale_key": self._ui_scale_key,
            "is_fullscreen": self._is_fullscreen,
            "keybinds": dict(self._keybinds),
        }
        storage.save_game_data(settings, self._high_score, self._engine)

    def _save_on_exit(self) -> None:
        try:
            if self._engine.state == GameState.PLAYING:
                self._engine.pause()
            self._save_data()
        except exceptions.TetrisError:
            pass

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
        self._save_data()

    def _cycle_ui_scale(self, step: int = 1) -> None:
        keys = list(UI_SCALES.keys())
        self._ui_scale_key = keys[(keys.index(self._ui_scale_key) + step) % len(keys)]
        if not self._is_fullscreen:
            self._screen = self._create_window()
        self._save_data()

    def _cycle_theme(self, step: int = 1) -> None:
        keys = list(THEMES.keys())
        self._theme_key = keys[(keys.index(self._theme_key) + step) % len(keys)]
        self._save_data()

    def _cycle_language(self, step: int = 1) -> None:
        self._lang = LANGUAGES[(LANGUAGES.index(self._lang) + step) % len(LANGUAGES)]
        self._save_data()

    def _show_error(self, message: str) -> None:
        self._error_message = message
        self._error_timer_ms = ERROR_BANNER_DURATION_MS

    def _reset_visual_effects(self) -> None:
        self._shake_timer_ms = 0
        self._shake_amp_x = 0
        self._shake_amp_y = 0
        self._clear_flash_rows = ()
        self._clear_flash_timer_ms = 0
        self._resume_countdown_ms = 0

    def _start_resume_countdown(self) -> None:
        self._open_screen(AppScreen.GAME)
        self._resume_countdown_ms = RESUME_COUNTDOWN_MS
        self._fall_timer_ms = 0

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

    def _sync_high_score(self) -> None:
        if self._engine.score > self._high_score:
            self._high_score = self._engine.score

    def _do_step_down(self) -> None:
        prev_lines = self._engine.lines_cleared
        prev_state = self._engine.state
        self._engine.step_down()
        self._sync_high_score()
        if self._engine.lines_cleared > prev_lines:
            self._trigger_line_clear_flash()
        if prev_state == GameState.PLAYING and self._engine.state == GameState.GAME_OVER:
            self._menu_index = 0
            self._save_data()

    def _do_hard_drop(self) -> None:
        prev_lines = self._engine.lines_cleared
        prev_state = self._engine.state
        dropped = self._engine.hard_drop()
        self._fall_timer_ms = 0
        self._sync_high_score()
        if dropped > 0:
            self._trigger_board_shake(0, 4)
        if self._engine.lines_cleared > prev_lines:
            self._trigger_line_clear_flash()
        if prev_state == GameState.PLAYING and self._engine.state == GameState.GAME_OVER:
            self._menu_index = 0
            self._save_data()

    def _open_screen(self, screen: AppScreen, reset_index: bool = True) -> None:
        self._current_screen = screen
        self._rebinding_action = None
        if screen != AppScreen.GAME:
            self._resume_countdown_ms = 0
        if reset_index:
            self._menu_index = 0

    def _get_current_actions(self) -> list[str]:
        if self._current_screen == AppScreen.MAIN_MENU:
            return ["play", "settings", "exit"]
        if self._current_screen == AppScreen.PLAY_POPUP:
            return ["continue", "new_game", "back"]
        if self._current_screen == AppScreen.SETTINGS:
            return list(SETTINGS_ITEMS)
        if self._current_screen == AppScreen.CONTROLS:
            return [*CONTROL_ACTIONS, "reset_defaults", "back"]
        if self._current_screen == AppScreen.GAME:
            if self._resume_countdown_ms > 0:
                return []
            if self._engine.state == GameState.PAUSED:
                return ["resume", "restart", "settings", "main_menu"]
            if self._engine.state == GameState.GAME_OVER:
                return ["play_again", "main_menu"]
        return []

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
        if self._current_screen == AppScreen.CONTROLS and self._rebinding_action is not None:
            self._apply_rebind_key(key)
            return

        if key == pygame.K_F11:
            self._toggle_fullscreen()
            return

        if self._current_screen == AppScreen.MAIN_MENU:
            self._handle_menu_nav_key(key)
        elif self._current_screen == AppScreen.PLAY_POPUP:
            if key == pygame.K_ESCAPE:
                self._open_screen(AppScreen.MAIN_MENU)
            else:
                self._handle_menu_nav_key(key)
        elif self._current_screen == AppScreen.SETTINGS:
            self._handle_settings_key(key)
        elif self._current_screen == AppScreen.CONTROLS:
            if key == pygame.K_ESCAPE:
                self._open_screen(AppScreen.SETTINGS)
            else:
                self._handle_menu_nav_key(key)
        elif self._current_screen == AppScreen.GAME:
            if self._engine.state == GameState.PLAYING:
                self._handle_playing_key(key)
            elif self._engine.state in (GameState.PAUSED, GameState.GAME_OVER):
                self._handle_game_overlay_key(key)

    def _handle_menu_nav_key(self, key: int) -> None:
        actions = self._get_current_actions()
        if not actions:
            return
        if key == pygame.K_UP:
            self._menu_index = (self._menu_index - 1) % len(actions)
        elif key == pygame.K_DOWN:
            self._menu_index = (self._menu_index + 1) % len(actions)
        elif key == pygame.K_RETURN:
            self._execute_action(actions[self._menu_index])

    def _handle_settings_key(self, key: int) -> None:
        actions = self._get_current_actions()
        if key == pygame.K_ESCAPE:
            self._open_screen(self._settings_return_screen)
            return
        if key == pygame.K_UP:
            self._menu_index = (self._menu_index - 1) % len(actions)
            return
        if key == pygame.K_DOWN:
            self._menu_index = (self._menu_index + 1) % len(actions)
            return

        current = actions[self._menu_index]
        if key == pygame.K_LEFT:
            self._change_setting(current, step=-1)
        elif key == pygame.K_RIGHT:
            self._change_setting(current, step=1)
        elif key == pygame.K_RETURN:
            self._execute_action(current)

    def _change_setting(self, action: str, step: int) -> None:
        if action == "display":
            self._toggle_fullscreen()
        elif action == "ui_scale":
            self._cycle_ui_scale(step)
        elif action == "theme":
            self._cycle_theme(step)
        elif action == "language":
            self._cycle_language(step)

    def _apply_rebind_key(self, key: int) -> None:
        if key == pygame.K_ESCAPE:
            self._rebinding_action = None
            return
        if key == pygame.K_RETURN:
            self._show_error("ENTER cannot be bound to a game action")
            return

        key_const = KEY_CODE_TO_CONST.get(key)
        if key_const is None:
            self._show_error("Unsupported key")
            return

        target_action = self._rebinding_action
        assert target_action is not None
        old_key = self._keybinds[target_action]
        for other_action, bound_key in self._keybinds.items():
            if other_action != target_action and bound_key == key_const:
                self._keybinds[other_action] = old_key
                break

        self._keybinds[target_action] = key_const
        self._rebinding_action = None
        self._save_data()

    def _handle_playing_key(self, key: int) -> None:
        if key in (pygame.K_ESCAPE, self._get_key_code("pause")):
            self._engine.pause()
            self._menu_index = 0
            self._save_data()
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

    def _handle_game_overlay_key(self, key: int) -> None:
        if self._resume_countdown_ms > 0:
            if key in (pygame.K_ESCAPE, self._get_key_code("pause")):
                self._resume_countdown_ms = 0
                self._menu_index = 0
            return

        if self._engine.state == GameState.PAUSED and key in (
            pygame.K_ESCAPE,
            self._get_key_code("pause"),
        ):
            self._start_resume_countdown()
            return
        self._handle_menu_nav_key(key)

    def _handle_mouse_motion(self, pos: tuple[int, int]) -> None:
        if not self._hitboxes or self._rebinding_action is not None:
            return
        canvas_pos = self._canvas.screen_to_canvas(
            pos, self._screen.get_size(), self._ui_scale_key, self._is_fullscreen
        )
        if canvas_pos is None:
            return

        actions = self._get_current_actions()
        for idx, action in enumerate(actions):
            rect = self._hitboxes.get(action)
            if rect is not None and rect.collidepoint(canvas_pos):
                self._menu_index = idx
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
                self._execute_action(action)
                return

    def _execute_action(self, action: str) -> None:
        # Главное меню
        if self._current_screen == AppScreen.MAIN_MENU:
            if action == "lang_badge":
                self._cycle_language()
            elif action == "play":
                if self._engine.state == GameState.PAUSED:
                    self._open_screen(AppScreen.PLAY_POPUP)
                else:
                    self._engine.start()
                    self._fall_timer_ms = 0
                    self._reset_visual_effects()
                    self._open_screen(AppScreen.GAME)
            elif action == "settings":
                self._settings_return_screen = AppScreen.MAIN_MENU
                self._open_screen(AppScreen.SETTINGS)
            elif action == "exit":
                self._running = False
            return

        # Попап CONTINUE / NEW GAME
        if self._current_screen == AppScreen.PLAY_POPUP:
            if action == "continue":
                self._start_resume_countdown()
            elif action == "new_game":
                self._engine.restart()
                self._fall_timer_ms = 0
                self._reset_visual_effects()
                self._save_data()
                self._open_screen(AppScreen.GAME)
            elif action == "back":
                self._open_screen(AppScreen.MAIN_MENU)
            return

        # Настройки
        if self._current_screen == AppScreen.SETTINGS:
            if action in ("display", "ui_scale", "theme", "language"):
                self._change_setting(action, step=1)
            elif action == "controls":
                self._open_screen(AppScreen.CONTROLS)
            elif action == "back":
                self._open_screen(self._settings_return_screen)
            return

        # Управление (перебинд клавиш)
        if self._current_screen == AppScreen.CONTROLS:
            if action in CONTROL_ACTIONS:
                self._rebinding_action = action
            elif action == "reset_defaults":
                self._keybinds = dict(DEFAULT_KEYBINDS)
                self._rebinding_action = None
                self._save_data()
            elif action == "back":
                self._open_screen(AppScreen.SETTINGS)
            return

        # Оверлеи PAUSED и GAME_OVER внутри игры
        if self._current_screen == AppScreen.GAME:
            if action == "resume":
                self._start_resume_countdown()
            elif action in ("restart", "play_again"):
                self._engine.restart()
                self._fall_timer_ms = 0
                self._reset_visual_effects()
                self._save_data()
            elif action == "settings":
                self._settings_return_screen = AppScreen.GAME
                self._open_screen(AppScreen.SETTINGS)
            elif action == "main_menu":
                if self._engine.state == GameState.GAME_OVER:
                    self._engine.return_to_menu()
                    self._reset_visual_effects()
                self._save_data()
                self._open_screen(AppScreen.MAIN_MENU)

    def _update(self, dt: int) -> None:
        if self._error_timer_ms > 0:
            self._error_timer_ms = max(0, self._error_timer_ms - dt)
            if self._error_timer_ms == 0:
                self._error_message = None

        if self._current_screen in (AppScreen.MAIN_MENU, AppScreen.PLAY_POPUP):
            self._menu_view.update_background(dt)

        if self._shake_timer_ms > 0:
            self._shake_timer_ms = max(0, self._shake_timer_ms - dt)

        if self._clear_flash_timer_ms > 0:
            self._clear_flash_timer_ms = max(0, self._clear_flash_timer_ms - dt)
            if self._clear_flash_timer_ms == 0:
                self._clear_flash_rows = ()

        if self._current_screen == AppScreen.GAME and self._resume_countdown_ms > 0:
            self._resume_countdown_ms = max(0, self._resume_countdown_ms - dt)
            if self._resume_countdown_ms == 0 and self._engine.state == GameState.PAUSED:
                self._engine.resume()
                self._fall_timer_ms = 0
            return

        if self._current_screen != AppScreen.GAME or self._engine.state != GameState.PLAYING:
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

        if self._current_screen == AppScreen.MAIN_MENU:
            self._hitboxes = self._menu_view.draw_main_menu(
                self._canvas,
                self._theme_key,
                self._lang,
                self._high_score,
                self._menu_index,
            )
        elif self._current_screen == AppScreen.PLAY_POPUP:
            self._menu_view.draw_main_menu(
                self._canvas,
                self._theme_key,
                self._lang,
                self._high_score,
                selected_index=0,
            )
            self._hitboxes = self._menu_view.draw_play_popup(
                self._canvas,
                self._theme_key,
                self._lang,
                self._menu_index,
                self._engine.level,
                self._engine.score,
            )
        elif self._current_screen == AppScreen.SETTINGS:
            self._hitboxes = self._menu_view.draw_settings(
                self._canvas,
                self._theme_key,
                self._lang,
                self._ui_scale_key,
                self._is_fullscreen,
                self._menu_index,
            )
        elif self._current_screen == AppScreen.CONTROLS:
            self._hitboxes = self._menu_view.draw_controls(
                self._canvas,
                self._theme_key,
                self._lang,
                self._keybinds,
                self._menu_index,
                self._rebinding_action,
            )
        elif self._current_screen == AppScreen.GAME:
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
            if self._resume_countdown_ms > 0:
                if self._resume_countdown_ms > 500:
                    countdown_text = str((self._resume_countdown_ms - 500 + 999) // 1000)
                else:
                    countdown_text = self._canvas.t(self._lang, "countdown_start")
                self._game_view.draw_countdown_overlay(
                    self._canvas, self._theme_key, countdown_text
                )
            elif self._engine.state == GameState.PAUSED:
                self._hitboxes = self._game_view.draw_pause_overlay(
                    self._canvas, self._theme_key, self._lang, self._menu_index
                )
            elif self._engine.state == GameState.GAME_OVER:
                self._hitboxes = self._game_view.draw_game_over_overlay(
                    self._canvas, self._engine, self._theme_key, self._lang, self._menu_index
                )

        if self._error_message is not None:
            self._canvas.draw_error_banner(self._error_message, self._theme_key)

        self._canvas.present(
            self._screen, self._theme_key, self._ui_scale_key, self._is_fullscreen
        )
        pygame.display.flip()