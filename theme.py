"""Central theme definitions.

Two fixed color palettes (LIGHT / DARK) are defined here and exposed through
a small set of helpers, so no screen hardcodes hex colors. Screens resolve colors
via :func:`get_palette` and build controls with the ``build_*`` helpers.

The palettes use explicit hex colors passed to Flet controls, so the look stays
identical regardless of the OS ``theme_mode`` (which is only used for the light/
dark toggle button).

New token names (bg, surface, primary, on_primary, primary_tint, border,
text, text_secondary, danger, danger_tint) are provided alongside the legacy
keys (background, card, accent, dashed_border, card_border, secondary_text)
for backward compatibility.
"""

import flet as ft

# ---------------------------------------------------------------------------
# Palettes
# ---------------------------------------------------------------------------

# name, background, card, text, secondary_text, accent, dashed_border, card_border
LIGHT = {
    "background": "#F5F6FB",
    "card": "#FFFFFF",
    "text": "#1D1F2B",
    "secondary_text": "#6B6F80",
    "accent": "#534AB7",
    "dashed_border": "#C9CBE0",
    "card_border": "#C9CBE0",
    # New token names (used by the redesigned UI)
    "bg": "#F7F6FB",
    "surface": "#FFFFFF",
    "primary": "#5B4BC4",
    "on_primary": "#FFFFFF",
    "primary_tint": "#EEEBFA",
    "border": "#DAD6EC",
    "text_secondary": "#6B687A",
    "danger": "#D93F3F",
    "danger_tint": "#FCE8E8",
}

DARK = {
    "background": "#12171C",
    "card": "#1A222A",
    "text": "#E8EEF3",
    "secondary_text": "#8B98A5",
    "accent": "#5DCAA5",
    "dashed_border": "#33414D",
    "card_border": "#26313B",
    # New token names (used by the redesigned UI)
    "bg": "#0E2527",
    "surface": "#143335",
    "primary": "#1FB5A3",
    "on_primary": "#06201F",
    "primary_tint": "#1E4A4C",
    "border": "#24494B",
    "text": "#E3F4F1",
    "text_secondary": "#8FB3B0",
    "danger": "#F59A9A",
    "danger_tint": "#4A2326",
}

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
# Helpers
# ---------------------------------------------------------------------------

def _color(hex_str: str) -> str:
    """Return hex string directly for Flet color properties."""
    return hex_str


def get_palette(is_dark: bool) -> dict:
    """Return the active palette colors as a ``name -> hex string`` mapping."""
    return DARK if is_dark else LIGHT


def is_dark_mode(page: ft.Page) -> bool:
    """Whether the app is currently in dark mode."""
    return page.theme_mode == ft.ThemeMode.DARK


def build_text(palette: dict, text: str, *, is_primary: bool = True,
               weight=ft.FontWeight.NORMAL, size: int = 16,
               overflow=None, max_lines=None) -> ft.Text:
    """A ``Text`` control coloured from the palette."""
    color = _color(palette["text"]) if is_primary else _color(palette["secondary_text"])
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
        bgcolor=_color(palette["card"]),
        shadow_color=_color(palette["card_border"]),
        content=ft.Container(
            padding=padding,
            border=ft.Border.all(1.5, _color(palette["card_border"])),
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
    """A filled button using the palette accent colour."""
    accent = _color(palette["accent"])
    return ft.Button(
        text,
        bgcolor=accent,
        color=_color(palette["card"]),
        style=ft.ButtonStyle(
            bgcolor=accent,
            color=_color(palette["card"]),
            shape=ft.RoundedRectangleBorder(radius=12),
        ),
        expand=expand,
        on_click=on_click,
    )


def build_dashed_border(palette: dict, thickness: int = 1) -> ft.Border:
    """A thin dashed border coloured from the palette's dashed-border colour."""
    return ft.Border.all(thickness, _color(palette["dashed_border"]))


def make_tile_container(palette: dict,
                        content: ft.Control,
                        *,
                        on_click=None,
                        enabled: bool = True) -> ft.Container:
    """Create a container with the shared dashed-border tile styling and hover effects.

    Resting: dashed border, card background.
    Hover: solid accent border, light accent tint background.
    Press: slight scale down (if enabled).
    """
    accent = _color(palette["accent"])
    surface = _color(palette["card"])
    muted_border = _color(palette["dashed_border"])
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


def theme_toggle_switch(page: ft.Page, on_change) -> ft.Switch:
    """A switch in the app bar used to toggle light/dark mode.

    ``on_change`` is expected to be ``page.on_theme_change`` (set in main.py).
    """
    return ft.Switch(
        key="theme-toggle",
        value=is_dark_mode(page),
        label="Dark Theme",
        thumb_icon=ft.Icons.DARK_MODE,
        on_change=on_change,
    )


def build_appbar(page: ft.Page, title: str, on_theme_change) -> ft.AppBar:
    """A shared app bar with a title and a theme-toggle switch."""
    return ft.AppBar(
        title=build_text(get_palette(is_dark_mode(page)), title,
                         is_primary=True, weight=ft.FontWeight.BOLD, size=20),
        center_title=True,
        actions=[
            ft.IconButton(
                icon=ft.Icons.SETTINGS_OUTLINED,
                tooltip="Settings",
                on_click=lambda _: page.run_task(page.push_route, "/settings"),
            ),
            theme_toggle_switch(page, on_theme_change),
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
    Hover: solid accent border, light accent tint, accent-colored icon/label.
    Press: ink ripple + slight scale down.

    If enabled=False (e.g. "More soon"), the tile is non-interactive:
    no hover, no click, no ripple, muted appearance.
    """
    accent = _color(palette["accent"])
    surface = _color(palette["card"])
    muted_border = _color(palette["dashed_border"])
    text_color = _color(palette["text"])
    muted_icon = _color(palette["secondary_text"])
    hover_tint = accent + "1A"

    ICON_SIZE = 34

    # Icon
    icon = ft.Icon(icon_name, size=ICON_SIZE, color=muted_icon)

    # Label
    label = build_text(palette, label_text, is_primary=True,
                       weight=ft.FontWeight.W_500, size=16)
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
