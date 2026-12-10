"""Profiles screen: list and create billing profiles."""

import flet as ft

from db import create_profile, list_profiles
from theme import (
    build_accent_button,
    build_card,
    build_text,
    get_palette,
    is_dark_mode,
)

from .accounts import ROUTE as ACCOUNTS_ROUTE

ROUTE = "/profiles"

ERROR_DIALOG = ft.AlertDialog(
    title=ft.Text("Error"),
    content=ft.Text("An error occurred"),
    actions=[
        ft.TextButton("OK", on_click=lambda e: e.control.page.pop_dialog()),
    ],
    on_dismiss=lambda e: e.control.page.pop_dialog(),
)


def build_content(page) -> ft.Column:
    p = get_palette(is_dark_mode(page))
    state = page.state

    profiles = list_profiles()

    def _set_name(e):
        state["new_name"] = e.control.value or ""

    def _set_owner(e):
        state["new_owner"] = e.control.value or ""

    cards = [
        build_card(
            p,
            title=pr["profile_name"],
            content=ft.Text(
                pr["owner_name"] or "No owner set",
                is_primary=False,
            ),
            on_tap=lambda _, name=pr["profile_name"]: page.navigate(ACCOUNTS_ROUTE, data={"profile": name}),
        )
        for pr in profiles
    ]

    return ft.Column(
        controls=[
            ft.Row(
                controls=[
                    ft.Text("Profiles", weight=ft.FontWeight.BOLD, size=22),
                    ft.Text(f"({len(profiles)})", size=16),
                ],
                spacing=8,
            ),
            ft.Divider(thickness=2),
            ft.Column(controls=cards, spacing=12, expand=True),
            # Add-profile form
            ft.Divider(thickness=2),
            build_card(
                p,
                title="Add profile",
                content=ft.Column(
                    controls=[
                        ft.TextField(label="Profile name", on_change=_set_name),
                        ft.TextField(label="Owner name", on_change=_set_owner),
                        build_accent_button(
                            "Add",
                            palette=p,
                            on_click=lambda _: _add_profile(page),
                        ),
                    ],
                    spacing=12,
                ),
            ),
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
    )


def _add_profile(page) -> None:
    name = page.state.get("new_name", "")
    owner = page.state.get("new_owner", "")
    if not name:
        return
    try:
        create_profile(name, owner)
    except ValueError as err:
        ERROR_DIALOG.content = ft.Text(str(err))
        page.show_dialog(ERROR_DIALOG)
        page.update()
        return
    finally:
        page.state["new_name"] = ""
        page.state["new_owner"] = ""
    page.update()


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
