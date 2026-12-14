"""Create profile screen."""

import flet as ft

from db import create_profile
from theme import (
    build_accent_button,
    build_card,
    build_text,
    get_palette,
    is_dark_mode,
)

ROUTE = "/profile/create"


def build_content(page) -> ft.Column:
    p = get_palette(is_dark_mode(page))
    state = page.state
    state.setdefault("new_name", "")
    state.setdefault("new_owner", "")
    error = ft.Text("", color=p["primary"], size=14)

    from db import list_profiles
    has_profiles = bool(list_profiles())

    def _set_name(e):
        state["new_name"] = e.control.value or ""

    def _set_owner(e):
        state["new_owner"] = e.control.value or ""

    def _go_back(_=None):
        state["new_name"] = ""
        state["new_owner"] = ""
        page.run_task(page.push_route, "/profiles")

    def _create(_):
        name = (state.get("new_name") or "").strip()
        owner = (state.get("new_owner") or "").strip()
        if not name or not owner:
            error.value = "Both fields are required."
            page.update()
            return
        try:
            create_profile(name, owner)
        except ValueError as err:
            error.value = str(err)
            page.update()
            return
        state["new_name"] = ""
        state["new_owner"] = ""
        page.run_task(page.push_route, "/profiles")

    def _on_name_submit(e):
        owner_val = (state.get("new_owner") or "").strip()
        if not owner_val:
            page.run_task(owner_field.focus)
        else:
            _create(e)

    def _on_owner_submit(e):
        _create(e)

    controls = []
    if has_profiles:
        controls.append(
            ft.Row(controls=[
                ft.IconButton(icon=ft.Icons.ARROW_BACK, tooltip="Back",
                             on_click=_go_back),
            ])
        )
    controls.append(build_text(p, "Create profile", is_primary=True,
                               weight=ft.FontWeight.BOLD, size=22))
    buttons = []
    if has_profiles:
        buttons.append(ft.OutlinedButton("Cancel", on_click=_go_back))
    buttons.append(build_accent_button("Create profile", palette=p, on_click=_create))
    name_field = ft.TextField(label="Profile name", on_change=_set_name, on_submit=_on_name_submit)
    owner_field = ft.TextField(label="Owner's name", on_change=_set_owner, on_submit=_on_owner_submit)
    controls.append(build_card(
        p,
        content=ft.Column(
            controls=[
                name_field,
                owner_field,
                error,
                ft.Row(controls=buttons, spacing=12),
            ],
            spacing=12,
        ),
    ))
    return ft.Column(controls=controls, spacing=12, scroll=ft.ScrollMode.AUTO)


def build_view(page: ft.Page, route: str) -> ft.View:
    from components import app_bar
    p = get_palette(is_dark_mode(page))
    return ft.View(
        route=route,
        controls=[
            app_bar("BillBox", page, actions=[ft.IconButton(
                icon=ft.Icons.CLOUD_UPLOAD,
                tooltip="Settings",
                on_click=lambda e: ([page.state.update({"settings_from":"/profile/create"}), page.navigate("/settings")]),
                icon_color=p["primary"],
            )]),
            ft.SafeArea(expand=True, content=ft.Container(padding=24, content=build_content(page))),
        ],
    )
