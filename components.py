"""Reusable UI helpers for the BillBox redesign.

Uses the token definitions from ``theme.py`` (bg, surface, primary, on_primary,
primary_tint, border, text, text_secondary, danger, danger_tint) so that all
colours come from the design tokens.
"""

import flet as ft
from typing import Callable
from theme import get_palette, is_dark_mode, make_bill_tile


def app_bar(title: str, page: ft.Page) -> ft.Container:
    """Top bar with title and surface background.

    Returns a ft.Container whose content is an ft.Row.
    The Row keeps only layout properties (controls, alignment, spacing).
    Padding, background and border are on the Container.
    """

    p = get_palette(is_dark_mode(page))

    left = ft.Container(
        width=28,
        height=28,
        border_radius=8,
        bgcolor=p["primary"],
        content=ft.Icon(ft.Icons.RECEIPT_LONG_ROUNDED, size=16, color=p["on_primary"]),
    )

    title_text = ft.Text(
        title,
        size=16,
        weight=ft.FontWeight.W_600,
        color=p["text"],
    )

    border_strip = ft.Container(height=1, bgcolor=p["border"])

    row = ft.Row(
        controls=[left, title_text],
        alignment=ft.MainAxisAlignment.START,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    # Wrap the row in a Container with padding, background and border
    container = ft.Container(
        content=row,
        padding=ft.Padding.symmetric(horizontal=12, vertical=10),
        bgcolor=p["surface"],
        border=ft.Border(bottom=ft.BorderSide(1, p["border"])),
    )

    # attach border strip under the row for the caller (outside the container)
    container.border_strip = border_strip

    return container


def page_header(title: str, subtitle: str, chip_text: str | None = None, palette: dict | None = None) -> ft.Column:
    """Page header with title, optional chip, and subtitle.

    - Title: size 26, weight W_700, colour from the ``text`` token.
    - Subtitle: size 13, colour from the ``text_secondary`` token, placed
      2 px below the title.
    - Optional chip aligned to the right of the title row:
      ``primary_tint`` background, ``primary`` text, size 12, weight W_600,
      border radius 20, padding 10 horizontal / 4 vertical.
    """
    if palette is None:
        # we need a page to determine dark mode; callers should pass palette.
        # For safety, default to light.
        palette = get_palette(False)
    p = palette

    title_text = ft.Text(
        title,
        size=26,
        weight=ft.FontWeight.W_700,
        color=p["text"],
    )
    subtitle_text = ft.Text(
        subtitle,
        size=13,
        color=p["text_secondary"],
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
            bgcolor=p["primary_tint"],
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
        spacing=2,  # 2 px gap
    )
    return header_column


def avatar(letter: str, palette: dict | None = None) -> ft.Container:
    """Circular avatar with the first letter.

    - 44 × 44 px.
    - ``primary_tint`` background.
    - Upper‑case first letter, centred, ``primary`` colour, size 18,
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
        bgcolor=p["primary_tint"],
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

    - Full width, height 52 px, border radius 14.
    - ``primary`` background, ``on_primary`` text colour.
    - Text weight W_600, size 15.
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
                ft.Text(text, size=15, weight=ft.FontWeight.W_600, color=p["on_primary"]),
            ],
            alignment=ft.MainAxisAlignment.START,
        ),
        style=ft.ButtonStyle(
            bgcolor=p["primary"],
            color=p["on_primary"],
            shape=ft.RoundedRectangleBorder(radius=14),
        ),
        width=None,  # full width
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

    A single ft.Text, size 18, weight W_600, color = text token, wrapped in an
    ft.Container with padding top 16, bottom 12, and NO extra left/right padding,
    so its left edge lines up exactly with the tiles below it (same horizontal
    content padding of 16px on every side).
    """
    p = get_palette(is_dark_mode(page))
    return ft.Container(
        content=ft.Text(
            text,
            size=18,
            weight=ft.FontWeight.W_600,
            color=p["text"],
        ),
        padding=ft.Padding(top=16, bottom=12),
    )


def back_button(on_click: Callable[..., None], page: ft.Page) -> ft.Row:
    """Compact back button aligned with the tile grid left edge.

    Width: fixed 112, height 40. Returned wrapped in ft.Row([button],
    alignment=ft.MainAxisAlignment.START) so the parent Column cannot stretch it.
    Do not use expand anywhere on this button or its container.

    Centering: pill content centered both ways. ft.Container with
    alignment=ft.Alignment.CENTER containing a Row(controls=[icon, text],
    alignment=ft.MainAxisAlignment.CENTER, vertical_alignment=
    ft.CrossAxisAlignment.CENTER, spacing=8, tight=True), with no extra
    top/bottom padding.

    Style: tonal, background primary_tint token, icon and text in primary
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
                    size=14,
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
        width=112,
        height=40,
        border_radius=14,
        bgcolor=p["primary_tint"],
        on_click=on_click,
        ink=True,
    )
    return ft.Row([pill], alignment=ft.MainAxisAlignment.START)
