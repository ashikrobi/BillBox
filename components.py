"""Reusable UI helpers for the BillBox redesign.

Uses the token definitions from ``theme.py`` (bg, surface, primary, on_primary,
soft, border, text, muted, danger, danger_soft) so that all colours come from
the design tokens.
"""

import flet as ft
from typing import Callable
from theme import get_palette, is_dark_mode, make_bill_tile, TextSize


def app_bar(
    title: str,
    page: ft.Page,
    leading: ft.Control | None = None,
    icon: ft.IconData | None = None,
    actions: list[ft.Control] | None = None,
) -> ft.AppBar:
    """Top bar with title and surface background.

    Returns a ft.AppBar with consistent styling across all pages:
    - Logo mark on the left of the title
    - Title text (profile name or "BillBox")
    - Optional trailing action controls
    """
    p = get_palette(is_dark_mode(page))

    # Logo mark: exactly 36x36 rounded square; bill pages pass their type
    # icon, and every other page falls back to the receipt icon.
    logo_icon = icon if icon is not None else ft.Icons.RECEIPT_LONG
    logo_container = ft.Container(
        width=36,
        height=36,
        bgcolor=p["primary"],
        border_radius=10,
        alignment=ft.Alignment(0, 0),
        expand=False,
        content=ft.Icon(logo_icon, color=p["on_primary"], size=20),
    )

    # Title text using the shared type scale
    title_text = ft.Text(
        title,
        size=TextSize.APP_BAR,
        weight=ft.FontWeight.W_600,
        color=p["text"],
        max_lines=1,
        overflow=ft.TextOverflow.ELLIPSIS,
    )

    # Title row with 12px spacing between logo and text, vertically centered
    title_row = ft.Row(
        controls=[logo_container, title_text],
        spacing=12,
        alignment=ft.MainAxisAlignment.START,
        expand=True,
    )

    # App bar with slightly roomier height and vertical padding
    return ft.AppBar(
        title=ft.Container(
            content=title_row,
            padding=ft.Padding(0, 0, 0, 12),  # bottom padding for roominess
            height=60,  # fixed app bar height
        ),
        bgcolor=p["surface"],
        leading=leading,
        leading_width=64 if leading else 16,
        center_title=False,
        actions=actions,
    )


def page_header(title: str, subtitle: str, chip_text: str | None = None, palette: dict | None = None) -> ft.Column:
    """Page header with title, optional chip, and subtitle.

    - Title: TextSize.TITLE, weight W_700, colour from the ``text`` token.
    - Subtitle: TextSize.BODY in the muted color, placed 2 px below the title.
    - Optional chip aligned to the right of the title row:
      ``soft`` background, ``primary`` text, size 12, weight W_600,
      border radius 20, padding 10 horizontal / 4 vertical.
    """
    if palette is None:
        # we need a page to determine dark mode; callers should pass palette.
        # For safety, default to light.
        palette = get_palette(False)
    p = palette

    title_text = ft.Text(
        title,
        size=TextSize.TITLE,
        weight=ft.FontWeight.W_700,
        color=p["text"],
    )
    subtitle_text = ft.Text(
        subtitle,
        size=TextSize.BODY,
        color=p["muted"],
    )
    chip = None
    if chip_text is not None:
        chip = ft.Container(
            content=ft.Text(
                chip_text,
                size=12,
                weight=ft.FontWeight.W_600,
                color=p["primary"],
            ),
            bgcolor=p["soft"],
            border_radius=20,
            padding=ft.Padding(10, 4, 10, 4),
        )
    title_controls = [title_text]
    if chip is not None:
        title_controls.append(chip)
    title_row = ft.Row(
        controls=title_controls,
        alignment=ft.MainAxisAlignment.START,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )
    header_column = ft.Column(
        controls=[title_row, subtitle_text],
        spacing=2,  # 2 px gap
    )
    return header_column


def avatar(letter: str, palette: dict | None = None) -> ft.Container:
    """Circular avatar with the first letter.

    - 44 × 44 px.
    - ``soft`` background.
    - Upper-case first letter, centred, ``primary`` colour, size 18,
      weight W_700.

    If a palette dict is provided it takes precedence; otherwise a light palette
    is used (this abstraction requires an external source of page context).
    """
    if palette is None:
        # we need a palette; here default to light as we cannot access the page
        palette = get_palette(False)
    p = palette
    return ft.Container(
        width=44,
        height=44,
        border_radius=22,  # circle
        bgcolor=p["soft"],
        content=ft.Text(
            letter.upper(),
            size=18,
            weight=ft.FontWeight.W_700,
            color=p["primary"],
        ),
        alignment=ft.Alignment(0, 0),
    )


def primary_button(text: str, icon: ft.IconData, on_click: Callable[..., None] | None = None, palette: dict | None = None) -> ft.Button:
    """Primary action button.

    - Full width, height 52 px, border radius 14.
    - ``primary`` background, ``on_primary`` text colour.
    - Text weight W_600, size LABEL.
    - Icon placed before the text.
    - Hover: slightly darker primary and a soft shadow that appears/grows.
    """
    if palette is None:
        # default to light palette; callers with page context should pass palette
        palette = get_palette(False)
    p = palette

    button = ft.Button(
        content=ft.Row(
            controls=[
                ft.Icon(icon, size=16, color=p["on_primary"]),
                ft.Text(text, size=TextSize.LABEL, weight=ft.FontWeight.W_600, color=p["on_primary"]),
            ],
            alignment=ft.MainAxisAlignment.START,
        ),
        style=ft.ButtonStyle(
            bgcolor=p["primary"],
            color=p["on_primary"],
            shape=ft.RoundedRectangleBorder(radius=14),
        ),
        expand=True,
        height=52,
        on_click=on_click,
    )

    def _on_hover(e):
        hovered = e.data == "true"
        if hovered:
            darker = ft.Colors.with_opacity(0.9, p["primary"])
            button.style = ft.ButtonStyle(
                bgcolor=darker,
                color=p["on_primary"],
                shape=ft.RoundedRectangleBorder(radius=14),
            )
        else:
            button.style = ft.ButtonStyle(
                bgcolor=p["primary"],
                color=p["on_primary"],
                shape=ft.RoundedRectangleBorder(radius=14),
            )
        button.update()

    button.on_hover = _on_hover
    return button


def dashed_tile(icon, label, on_click=None, palette=None):
    """A reusable tile matching the original welcome-page design.

    Icon above the label, transparent resting state with a dashed border, that
    turns solid and tints on hover and presses. Colours, radius and hover all
    come from theme.py tokens through :func:`make_bill_tile`, so it renders the
    same in light and dark themes. ``palette`` is optional (defaults to light);
    callers with page context should pass it.
    """
    if palette is None:
        palette = get_palette(False)
    return make_bill_tile(palette, icon, label, on_click=on_click)
# ---------------------------------------------------------------------------
RADIUS_CARD = 14
RADIUS_BUTTON = 14
RADIUS_CHIP = 20
SPACING_8 = 8
SPACING_16 = 16
SPACING_24 = 24


def page_subtitle(text: str, page: ft.Page) -> ft.Container:
    """Subtitle text under the app bar, aligned with the tile grid left edge.

    A single ft.Text, size TextSize.BODY, weight W_400, muted colour,
    with max_lines/ellipsis so it never breaks layout.
    """
    p = get_palette(is_dark_mode(page))
    return ft.Container(
        content=ft.Text(
            text,
            size=TextSize.BODY,
            weight=ft.FontWeight.W_400,
            color=ft.Colors.with_opacity(0.6, ft.Colors.ON_SURFACE),
            max_lines=2,
            overflow=ft.TextOverflow.ELLIPSIS,
            text_align=ft.TextAlign.LEFT,
        ),
        padding=ft.Padding.only(left=0, top=12, right=24, bottom=12),
    )


def back_button(on_click: Callable[..., None], page: ft.Page, full_width: bool = False) -> ft.Row:
    """Compact back button aligned with the tile grid left edge.

    Width: fixed 112, height 40. Returned wrapped in ft.Row([button],
    alignment=ft.MainAxisAlignment.START) so the parent Column cannot stretch it.
    The compact form does not use expand anywhere on this button or its container.

    full_width=True drops the fixed 112px width, makes the button expand to the
    full width of the parent Row and returns a Row without the START alignment.

    Centering: pill content centered both ways. ft.Container with
    alignment=ft.Alignment.CENTER containing a Row(controls=[icon, text],
    alignment=ft.MainAxisAlignment.CENTER, vertical_alignment=
    ft.CrossAxisAlignment.CENTER, spacing=8, tight=True), with no extra
    top/bottom padding.

    Style: tonal, background soft token, icon and text in primary
    token color, no border, radius 14, icon ARROW_BACK_ROUNDED size 18,
    text "Back" size 14 weight W_600, hover slightly stronger tint.

    on_click and ink=True on the Container. Sits left-aligned with 16px
    space above it. Left edge matches the tiles and the subtitle.
    """
    p = get_palette(is_dark_mode(page))
    pill = ft.Container(
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.ARROW_BACK_ROUNDED, size=18, color=p["primary"]),
                ft.Text(
                    "Back",
                    size=TextSize.BODY,
                    weight=ft.FontWeight.W_600,
                    color=p["text"],
                ),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=8,
            tight=True,
        ),
        alignment=ft.Alignment.CENTER,
        width=None if full_width else 112,
        height=40,
        border_radius=14,
        bgcolor=p["soft"],
        on_click=on_click,
        ink=True,
    )
    if full_width:
        pill.expand = True
        return ft.Row([pill])
    return ft.Row([pill], alignment=ft.MainAxisAlignment.START)
