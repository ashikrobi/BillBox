"""Home screen (placeholder)."""

import flet as ft

from theme import (
    build_accent_button,
    build_card,
    build_text,
    get_palette,
    is_dark_mode,
)

from .accounts import ROUTE as ACCOUNTS_ROUTE
from .profiles import ROUTE as PROFILES_ROUTE

ROUTE = "/home"


def build_content(page) -> ft.Column:
    p = get_palette(is_dark_mode(page))
    return ft.Column(
        controls=[
            build_text(p, "BillBox", is_primary=True,
                       weight=ft.FontWeight.BOLD, size=34),
            build_text(p, "Your personal bill manager.",
                       is_primary=False, size=16),
            ft.Divider(thickness=2),
            build_card(
                p,
                title="Coming soon",
                content=build_text(
                    p,
                    "Add your profiles and utility accounts here. "
                    "Use the buttons below to get started.",
                    is_primary=False,
                    size=15,
                ),
            ),
            ft.Row(
                controls=[
                    build_accent_button(
                        "My Profiles",
                        palette=p,
                        on_click=lambda _: page.navigate(PROFILES_ROUTE),
                    ),
                    ft.Button(
                        "My Accounts",
                        color=p["accent"],
                        bgcolor="transparent",
                        style=ft.ButtonStyle(
                            color=p["accent"],
                            bgcolor="transparent",
                            shape=ft.RoundedRectangleBorder(radius=12),
                        ),
                        on_click=lambda _: page.navigate(ACCOUNTS_ROUTE),
                    ),
                ],
                spacing=12,
            ),
            build_text(p, "Version 0.1.0", is_primary=False, size=12),
        ],
        spacing=16,
        expand=True,
    )


def build_view(page: ft.Page, route: str) -> ft.View:
    return ft.View(
        route=route,
        controls=[
            ft.AppBar(
                title=build_text(get_palette(is_dark_mode(page)), "BillBox",
                                 is_primary=True, weight=ft.FontWeight.BOLD),
                center_title=True,
            ),
            ft.SafeArea(expand=True, content=build_content(page)),
        ],
    )
