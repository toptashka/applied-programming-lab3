from pathlib import Path

import pygame

from src.config import (
    BASE_CANVAS_HEIGHT,
    BASE_CANVAS_WIDTH,
    MODERN_PIECE_COLORS,
    THEMES,
    TRANSLATIONS,
    TetrominoType,
)

RETRO_FONT_PATH: Path = (
    Path(__file__).resolve().parents[2] / "assets" / "fonts" / "PressStart2P-Regular.ttf"
)


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    clean = hex_color.lstrip("#")
    return (int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16))


def shade_rgb(rgb: tuple[int, int, int], amount: float) -> tuple[int, int, int]:
    target = 255 if amount >= 0 else 0
    factor = abs(amount)
    return (
        max(0, min(255, round(rgb[0] + (target - rgb[0]) * factor))),
        max(0, min(255, round(rgb[1] + (target - rgb[1]) * factor))),
        max(0, min(255, round(rgb[2] + (target - rgb[2]) * factor))),
    )


class UICanvas:
    def __init__(self) -> None:
        self.surface = pygame.Surface((BASE_CANVAS_WIDTH, BASE_CANVAS_HEIGHT))
        self._font_cache: dict[tuple[str, int, bool], pygame.font.Font] = {}

    def get_theme(self, theme_key: str) -> dict[str, object]:
        return THEMES.get(theme_key, THEMES["classic_lcd"])

    def color(self, theme: dict[str, object], key: str) -> tuple[int, int, int]:
        return hex_to_rgb(str(theme[key]))

    def t(self, lang: str, key: str) -> str:
        return TRANSLATIONS.get(lang, TRANSLATIONS["en"]).get(
            key, TRANSLATIONS["en"].get(key, key.upper())
        )

    def _get_font(self, style: str, size: int, bold: bool = True) -> pygame.font.Font:
        cache_key = (style, size, bold)
        if cache_key not in self._font_cache:
            if style == "modern":
                self._font_cache[cache_key] = pygame.font.SysFont(
                    "segoeui,arial,dejavusans", size, bold=bold
                )
            else:
                retro_size = max(8, round(size * 0.68))
                try:
                    self._font_cache[cache_key] = pygame.font.Font(
                        str(RETRO_FONT_PATH), retro_size
                    )
                except (OSError, pygame.error):
                    self._font_cache[cache_key] = pygame.font.SysFont(
                        "consolas,couriernew,dejavusansmono", size, bold=bold
                    )
        return self._font_cache[cache_key]

    def get_canvas_rect(
        self,
        window_size: tuple[int, int],
        ui_scale_key: str,
        is_fullscreen: bool,
    ) -> pygame.Rect:
        win_w, win_h = window_size
        fit_scale = min(win_w / BASE_CANVAS_WIDTH, win_h / BASE_CANVAS_HEIGHT)

        if is_fullscreen:
            fs_ratios = {"small": 0.72, "medium": 0.86, "large": 1.0}
            scale = max(0.3, fit_scale * fs_ratios.get(ui_scale_key, 0.86))
        else:
            scale = max(0.3, fit_scale)

        target_w = max(1, int(BASE_CANVAS_WIDTH * scale))
        target_h = max(1, int(BASE_CANVAS_HEIGHT * scale))
        return pygame.Rect((win_w - target_w) // 2, (win_h - target_h) // 2, target_w, target_h)

    def screen_to_canvas(
        self,
        pos: tuple[int, int],
        window_size: tuple[int, int],
        ui_scale_key: str,
        is_fullscreen: bool,
    ) -> tuple[int, int] | None:
        rect = self.get_canvas_rect(window_size, ui_scale_key, is_fullscreen)
        if not rect.collidepoint(pos):
            return None
        cx = int((pos[0] - rect.x) * BASE_CANVAS_WIDTH / rect.width)
        cy = int((pos[1] - rect.y) * BASE_CANVAS_HEIGHT / rect.height)
        return (cx, cy)

    def present(
        self,
        screen: pygame.Surface,
        theme_key: str,
        ui_scale_key: str,
        is_fullscreen: bool,
    ) -> None:
        theme = self.get_theme(theme_key)
        bg = self.color(theme, "bg")
        outer_bg = shade_rgb(bg, -0.18) if theme["style"] == "retro" else (10, 10, 10)
        screen.fill(outer_bg)

        target = self.get_canvas_rect(screen.get_size(), ui_scale_key, is_fullscreen)
        if theme["style"] == "modern":
            scaled = pygame.transform.smoothscale(self.surface, target.size)
        else:
            scaled = pygame.transform.scale(self.surface, target.size)
        screen.blit(scaled, target.topleft)

    def draw_text(
        self,
        text: str,
        rect: pygame.Rect,
        style: str,
        size: int,
        color: tuple[int, int, int],
        align: str = "center",
    ) -> None:
        antialias = style == "modern"
        rendered = self._get_font(style, size).render(text, antialias, color)
        text_rect = rendered.get_rect(centery=rect.centery)
        if align == "left":
            text_rect.left = rect.left
        elif align == "right":
            text_rect.right = rect.right
        else:
            text_rect.centerx = rect.centerx
        self.surface.blit(rendered, text_rect)

    def draw_retro_cell(
        self,
        x: int,
        y: int,
        size: int,
        bg_rgb: tuple[int, int, int],
        ink_rgb: tuple[int, int, int],
        surface: pygame.Surface | None = None,
    ) -> None:
        target = self.surface if surface is None else surface
        s = size - 2
        outer = pygame.Rect(x, y, s, s)
        pygame.draw.rect(target, bg_rgb, outer)
        pygame.draw.rect(target, ink_rgb, outer, width=2)
        inset = max(4, round(s * 0.24))
        pygame.draw.rect(target, ink_rgb, pygame.Rect(x + inset, y + inset, s - inset * 2, s - inset * 2))

    def draw_bevel_cell(
        self,
        x: int,
        y: int,
        size: int,
        base_rgb: tuple[int, int, int],
        surface: pygame.Surface | None = None,
    ) -> None:
        target = self.surface if surface is None else surface
        s = size - 2
        b = max(3, round(s * 0.2))

        pygame.draw.polygon(target, shade_rgb(base_rgb, 0.42), [(x, y), (x + s, y), (x + s - b, y + b), (x + b, y + b)])
        pygame.draw.polygon(target, shade_rgb(base_rgb, 0.18), [(x, y), (x + b, y + b), (x + b, y + s - b), (x, y + s)])
        pygame.draw.polygon(target, shade_rgb(base_rgb, -0.26), [(x + s, y), (x + s, y + s), (x + s - b, y + s - b), (x + s - b, y + b)])
        pygame.draw.polygon(target, shade_rgb(base_rgb, -0.46), [(x + b, y + s - b), (x + s - b, y + s - b), (x + s, y + s), (x, y + s)])
        pygame.draw.rect(target, base_rgb, pygame.Rect(x + b, y + b, s - b * 2, s - b * 2))

    def draw_cell(
        self,
        x: int,
        y: int,
        size: int,
        theme: dict[str, object],
        piece_type: TetrominoType,
        bg_override: tuple[int, int, int] | None = None,
    ) -> None:
        if theme["style"] == "modern":
            self.draw_bevel_cell(x, y, size, hex_to_rgb(MODERN_PIECE_COLORS[piece_type]))
        else:
            bg_rgb = bg_override if bg_override is not None else self.color(theme, "board_bg")
            self.draw_retro_cell(x, y, size, bg_rgb, self.color(theme, "ink"))

    def draw_screen_border(self, theme: dict[str, object]) -> None:
        if theme["style"] == "modern":
            pygame.draw.rect(
                self.surface,
                self.color(theme, "muted"),
                pygame.Rect(12, 12, BASE_CANVAS_WIDTH - 24, BASE_CANVAS_HEIGHT - 24),
                width=2,
            )
        else:
            pygame.draw.rect(
                self.surface,
                self.color(theme, "ink"),
                pygame.Rect(12, 12, BASE_CANVAS_WIDTH - 24, BASE_CANVAS_HEIGHT - 24),
                width=4,
            )
            pygame.draw.rect(
                self.surface,
                self.color(theme, "secondary"),
                pygame.Rect(18, 18, BASE_CANVAS_WIDTH - 36, BASE_CANVAS_HEIGHT - 36),
                width=2,
            )

    def draw_screen_frame(self, theme: dict[str, object]) -> None:
        self.surface.fill(self.color(theme, "bg"))
        self.draw_screen_border(theme)

    def draw_button(
        self,
        rect: pygame.Rect,
        label: str,
        theme: dict[str, object],
        selected: bool,
        font_size: int = 20,
    ) -> pygame.Rect:
        style = str(theme["style"])
        is_modern = style == "modern"
        shadow = (0, 0, 0) if is_modern else self.color(theme, "secondary" if selected else "muted")
        pygame.draw.rect(self.surface, shadow, rect.move(4, 4))

        fill = self.color(theme, "accent" if selected else "surface")
        border = self.color(theme, "accent" if selected else ("muted" if is_modern else "ink"))
        pygame.draw.rect(self.surface, fill, rect)
        pygame.draw.rect(self.surface, border, rect, width=2 if is_modern else 3)

        text_color = self.color(theme, "accent_ink" if selected else "ink")
        self.draw_text(f"> {label}" if selected else label, rect, style, font_size, text_color)
        return rect

    def draw_header(self, title: str, theme: dict[str, object]) -> None:
        style = str(theme["style"])
        self.draw_text(title, pygame.Rect(32, 34, BASE_CANVAS_WIDTH - 64, 42), style, 28, self.color(theme, "ink"))
        pygame.draw.rect(
            self.surface,
            self.color(theme, "muted" if style == "modern" else "ink"),
            pygame.Rect(32, 84, BASE_CANVAS_WIDTH - 64, 3),
        )

    def draw_footer(self, hint: str, theme: dict[str, object]) -> None:
        style = str(theme["style"])
        pygame.draw.rect(self.surface, self.color(theme, "bg"), pygame.Rect(20, BASE_CANVAS_HEIGHT - 64, BASE_CANVAS_WIDTH - 40, 44))
        pygame.draw.rect(
            self.surface,
            self.color(theme, "muted" if style == "modern" else "secondary"),
            pygame.Rect(32, BASE_CANVAS_HEIGHT - 64, BASE_CANVAS_WIDTH - 64, 2),
        )
        self.draw_text(hint, pygame.Rect(24, BASE_CANVAS_HEIGHT - 56, BASE_CANVAS_WIDTH - 48, 28), style, 13, self.color(theme, "secondary"))

    def draw_dim_overlay(self, theme: dict[str, object], alpha: int = 120) -> None:
        overlay = pygame.Surface((BASE_CANVAS_WIDTH - 40, BASE_CANVAS_HEIGHT - 40), pygame.SRCALPHA)
        base = self.color(theme, "ink") if theme["style"] == "retro" else (0, 0, 0)
        overlay.fill((base[0], base[1], base[2], alpha))
        self.surface.blit(overlay, (20, 20))

    def draw_modal_box(self, rect: pygame.Rect, title: str, theme: dict[str, object]) -> None:
        style = str(theme["style"])
        is_modern = style == "modern"
        pygame.draw.rect(self.surface, (0, 0, 0) if is_modern else self.color(theme, "ink"), rect.move(6, 6))
        pygame.draw.rect(self.surface, self.color(theme, "bg"), rect)
        pygame.draw.rect(self.surface, self.color(theme, "muted" if is_modern else "ink"), rect, width=2 if is_modern else 4)
        pygame.draw.rect(self.surface, self.color(theme, "secondary"), rect.inflate(-12, -12), width=1 if is_modern else 2)
        self.draw_text(title, pygame.Rect(rect.x, rect.y + 20, rect.w, 34), style, 24, self.color(theme, "ink"))
        pygame.draw.rect(self.surface, self.color(theme, "secondary"), pygame.Rect(rect.x + 24, rect.y + 62, rect.w - 48, 2))

    def draw_error_banner(self, message: str, theme_key: str) -> None:
        theme = self.get_theme(theme_key)
        style = str(theme["style"])
        banner = pygame.Rect(24, 24, BASE_CANVAS_WIDTH - 48, 42)
        bg = (180, 42, 42) if style == "modern" else self.color(theme, "ink")
        fg = (255, 255, 255) if style == "modern" else self.color(theme, "bg")
        pygame.draw.rect(self.surface, bg, banner)
        pygame.draw.rect(self.surface, fg, banner, width=2)
        self.draw_text(f"[!] {message[:48]}", banner, style, 13, fg)