"""Central theme definitions.

Two fixed Teal palettes (LIGHT / DARK) are defined here and exposed through
a small set of helpers, so no screen hardcodes hex colors. Screens resolve colors
via :func:`get_colors` and build controls with the ``build_*`` helpers.

The app follows the phone's system theme: ``page.theme_mode`` is SYSTEM and
the palette is chosen by :func:`get_colors` based on
``page.platform_brightness``.

Token names: bg, surface, border, text, muted, primary, soft, on_primary,
danger, danger_soft.
"""

import flet as ft

# ---------------------------------------------------------------------------
# Palettes
# ---------------------------------------------------------------------------

LIGHT = {
    "bg": "#F2F8F7",
    "surface": "#FFFFFF",
    "border": "#CFE3E0",
    "text": "#12201F",
    "muted": "#5B7370",
    "primary": "#0F766E",
    "soft": "#DDF1EE",
    "on_primary": "#FFFFFF",
    "danger": "#DC2626",
    "danger_soft": "#FDE8E8",
}

DARK = {
    "bg": "#0D1514",
    "surface": "#152120",
    "border": "#25403D",
    "text": "#E8F4F2",
    "muted": "#8FB0AB",
    "primary": "#2DD4BF",
    "soft": "#17332F",
    "on_primary": "#04201C",
    "danger": "#F87171",
    "danger_soft": "#3A1D22",
}


def get_colors(page: ft.Page) -> dict:
    """Return the active Teal palette (LIGHT or DARK) for *page*.

    - If ``page.theme_mode`` is ``ft.ThemeMode.LIGHT`` or ``ft.ThemeMode.DARK``: use that.
    - If ``page.theme_mode`` is ``ft.ThemeMode.SYSTEM``: follow ``page.platform_brightness``.
    """
    if page.theme_mode == ft.ThemeMode.LIGHT:
        return LIGHT
    if page.theme_mode == ft.ThemeMode.DARK:
        return DARK
    return LIGHT if page.platform_brightness == ft.Brightness.LIGHT else DARK

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
CARD_RADIUS = 16
TILE_RADIUS = 12
TILE_PADDING = ft.Padding.symmetric(vertical=26, horizontal=16)
TILE_BORDER_WIDTH = 1.5
TILE_ANIMATION_DURATION = 150
TILE_ANIMATION_CURVE = ft.AnimationCurve.EASE_OUT

# ---------------------------------------------------------------------------
# Text size scale (shared type scale)
# ---------------------------------------------------------------------------
class TextSize:
    APP_BAR = 18
    TITLE = 22
    BODY = 14
    LABEL = 15


# ---------------------------------------------------------------------------


# Helpers
# ---------------------------------------------------------------------------

def _color(hex_str: str) -> str:
    """Return hex string directly for Flet color properties."""
    return hex_str


def get_palette(is_dark: bool) -> dict:
    """Return the active palette colors as a ``name -> hex string`` mapping."""
    return DARK if is_dark else LIGHT


def is_dark_mode(page: ft.Page) -> bool:
    """Whether the app is currently in dark mode (including SYSTEM with dark platform)."""
    return get_colors(page) is DARK


def build_text(palette: dict, text: str, *, is_primary: bool = True,
               weight=ft.FontWeight.NORMAL, size: int = 16,
               overflow=None, max_lines=None) -> ft.Text:
    """A ``Text`` control coloured from the palette."""
    color = _color(palette["text"]) if is_primary else _color(palette["muted"])
    return ft.Text(text, color=color, weight=weight, size=size,
                   overflow=overflow, max_lines=max_lines)


def build_card(palette: dict, *, padding: int = 24, radius: int = CARD_RADIUS,
               expand: bool = False, content=None, title: str | None = None) -> ft.Card:
    """A rounded card (16px radius by default) coloured from the palette."""
    inner: list = []
    if title:
        inner.append(build_text(palette, title, is_primary=True,
                                weight=ft.FontWeight.BOLD, size=20))
    if content is not None:
        inner.append(content)
    return ft.Card(
        shape=ft.RoundedRectangleBorder(radius=radius),
        bgcolor=_color(palette["surface"]),
        shadow_color=_color(palette["border"]),
        content=ft.Container(
            padding=padding,
            border=ft.Border.all(1.5, _color(palette["border"])),
            content=ft.Column(
                controls=inner,
                spacing=12,
                expand=expand,
            ),
        ),
        expand=expand,
    )


def build_accent_button(text: str, *, palette: dict, expand: bool = False,
                        on_click=None) -> ft.Button:
    """A filled button using the palette primary colour."""
    primary = _color(palette["primary"])
    return ft.Button(
        text,
        bgcolor=primary,
        color=_color(palette["on_primary"]),
        style=ft.ButtonStyle(
            bgcolor=primary,
            color=_color(palette["on_primary"]),
            shape=ft.RoundedRectangleBorder(radius=12),
        ),
        expand=expand,
        on_click=on_click,
    )


def build_dashed_border(palette: dict, thickness: int = 1) -> ft.Border:
    """A thin dashed border coloured from the palette's border colour."""
    return ft.Border.all(thickness, _color(palette["border"]))


def make_tile_container(palette: dict,
                        content: ft.Control,
                        *,
                        on_click=None,
                        enabled: bool = True) -> ft.Container:
    """Create a container with the shared dashed-border tile styling and hover effects.

    Resting: dashed border, card background.
    Hover: solid primary border, light primary tint background.
    Press: slight scale down (if enabled).
    """
    accent = _color(palette["primary"])
    surface = _color(palette["surface"])
    muted_border = _color(palette["border"])
    hover_tint = accent + "1A"

    tile = ft.Container(
        content=content,
        padding=TILE_PADDING,
        border_radius=TILE_RADIUS,
        bgcolor=surface if enabled else None,
        border=ft.Border.all(TILE_BORDER_WIDTH, muted_border),
        ink=enabled,
        animate=ft.Animation(TILE_ANIMATION_DURATION, TILE_ANIMATION_CURVE),
        animate_scale=ft.Animation(TILE_ANIMATION_DURATION, TILE_ANIMATION_CURVE),
        scale=1.0,
        alignment=ft.Alignment.CENTER,
    )

    if enabled:
        def _on_hover(e):
            hovered = e.data == "true"
            if hovered:
                tile.border = ft.Border.all(TILE_BORDER_WIDTH, accent)
                tile.bgcolor = hover_tint
            else:
                tile.border = ft.Border.all(TILE_BORDER_WIDTH, muted_border)
                tile.bgcolor = surface
            e.control.update()

        def _on_click(e):
            tile.scale = 0.97
            tile.update()
            if on_click is not None:
                on_click(e)
            tile.scale = 1.0
            tile.update()

        tile.cursor = ft.MouseCursor.CLICK
        tile.on_hover = _on_hover
        tile.on_click = _on_click
    else:
        tile.cursor = ft.MouseCursor.BASIC

    return tile


def build_appbar(page: ft.Page, title: str) -> ft.AppBar:
    """A shared app bar with a title."""
    return ft.AppBar(
        title=build_text(get_colors(page), title,
                         is_primary=True, weight=ft.FontWeight.BOLD, size=20),
        center_title=True,
        actions=[
            ft.IconButton(
                icon=ft.Icons.SETTINGS_OUTLINED,
                tooltip="Settings",
                on_click=lambda _: page.run_task(page.push_route, "/settings"),
            ),
        ],
    )


def build_pay_bill_tile(palette: dict, *, on_click=None) -> ft.Container:
    """A dashed tile that fills in on hover/press (reusable)."""
    return make_bill_tile(palette, ft.Icons.PAYMENTS_OUTLINED, "Pay Bill", on_click=on_click)


def build_paid_bills_tile(palette: dict, *, on_click=None) -> ft.Container:
    """A dashed tile for Paid Bills that fills in on hover/press (reusable)."""
    return make_bill_tile(palette, ft.Icons.RECEIPT_LONG, "Paid Bills", on_click=on_click)


def make_bill_tile(palette: dict,
                   icon_name: ft.IconData,
                   label_text: str,
                   *,
                   on_click=None,
                   enabled: bool = True) -> ft.Container:
    """Reusable bill-type tile with hover/press feedback.

    Resting: dashed border, transparent background, muted icon/label.
    Hover: solid primary border, light primary tint, primary-colored icon/label.
    Press: ink ripple + slight scale down.

    If enabled=False (e.g. "More soon"), the tile is non-interactive:
    no hover, no click, no ripple, muted appearance.
    """
    accent = _color(palette["primary"])
    surface = _color(palette["surface"])
    muted_border = _color(palette["border"])
    text_color = _color(palette["text"])
    muted_icon = _color(palette["muted"])
    hover_tint = accent + "1A"

    ICON_SIZE = 34

    # Icon
    icon = ft.Icon(icon_name, size=ICON_SIZE, color=muted_icon)

    # Label
    label = build_text(palette, label_text, is_primary=True,
                       weight=ft.FontWeight.W_600, size=TextSize.LABEL)
    label.color = text_color if enabled else muted_icon

    # Content column (icon + label)
    content = ft.Column(
        controls=[icon, label],
        spacing=8,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )

    # Use shared tile container for base styling
    tile = make_tile_container(palette, content, on_click=on_click, enabled=enabled)

    # Override hover handler for bill tiles to also change icon/label colours
    if enabled:
        def _on_hover(e):
            hovered = e.data == "true"
            if hovered:
                tile.border = ft.Border.all(TILE_BORDER_WIDTH, accent)
                tile.bgcolor = hover_tint
                icon.color = accent
                label.color = accent
            else:
                tile.border = ft.Border.all(TILE_BORDER_WIDTH, muted_border)
                tile.bgcolor = surface
                icon.color = muted_icon
                label.color = text_color
            e.control.update()

        tile.on_hover = _on_hover
    return tile


# ---------------------------------------------------------------------------
# Radius constants (new tokens)
# ---------------------------------------------------------------------------
RADIUS_CARD = 14
RADIUS_BUTTON = 14
RADIUS_CHIP = 20
SPACING_8 = 8
SPACING_16 = 16
SPACING_24 = 24
