"""Settings screen: theme toggle and app info."""

import flet as ft

from db import get_db_path
from theme import (
    build_card,
    build_text,
    get_palette,
    is_dark_mode,
)

ROUTE = "/settings"


def build_content(page) -> ft.Column:
    p = get_palette(is_dark_mode(page))

    return ft.Column(
        controls=[
            ft.Text(
                "Settings",
                size=28,
                weight=ft.FontWeight.BOLD,
                color=p["text"],
            ),
            ft.Divider(thickness=2),
            build_card(
                p,
                title="Theme",
                content=ft.Row(
                    controls=[
                        ft.Text(
                            f"Current: {'Dark' if is_dark_mode(page) else 'Light'}",
                            is_primary=False,
                        ),
                        ft.Switch(
                            value=is_dark_mode(page),
                            label="Dark Theme",
                            thumb_icon=ft.Icons.DARK_MODE,
                            on_change=page.on_theme_change,
                        ),
                    ],
                    spacing=12,
                ),
            ),
            ft.Divider(thickness=2),
            build_card(
                p,
                title="About",
                content=ft.Column(
                    controls=[
                        build_text(p, "BillBox", is_primary=True,
                                  weight=ft.FontWeight.BOLD, size=20),
                        build_text(p, "A simple bill & expense manager.",
                                  is_primary=False, size=15),
                        ft.Divider(thickness=1),
                        build_text(p, f"Storage: {get_db_path()}", is_primary=False, size=14),
                        build_text(p, f"Flet {ft.__version__}", is_primary=False, size=14),
                    ],
                    spacing=8,
                ),
            ),
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
    )


def build_view(page: ft.Page, route: str) -> ft.View:
    return ft.View(
        route=route,
        controls=[
            ft.AppBar(
                title=build_text(get_palette(is_dark_mode(page)), "Settings",
                                 is_primary=True, weight=ft.FontWeight.BOLD),
                center_title=True,
            ),
            ft.SafeArea(expand=True, content=build_content(page)),
        ],
    )
