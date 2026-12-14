"""Profile list screen."""

import flet as ft

from db import delete_profile, list_profiles, update_profile, get_profile_by_name
from theme import (
    build_accent_button,
    build_text,
    get_palette,
    is_dark_mode,
    make_tile_container,
)
from components import app_bar, page_header, avatar, primary_button
from .profile_home import ROUTE as PROFILE_HOME_ROUTE

ROUTE = "/profiles"
CREATE_ROUTE = "/profile/create"


def _initials(name: str) -> str:
    parts = (name or "").split()
    return "".join(p[0] for p in parts if p)[:2].upper() or "?"


def build_content(page) -> ft.Column:
    p = get_palette(is_dark_mode(page))

    cards_col = ft.Column(controls=[], spacing=12, expand=True)

    def _open_profile(name):
        page.state["profile"] = name
        page.run_task(page.push_route, PROFILE_HOME_ROUTE)

    def _show_snack(msg):
        page.show_dialog(ft.SnackBar(content=ft.Text(msg), duration=2000))
        page.update()

    def _make_card(pr):
        name = pr["profile_name"]
        owner = pr.get("owner_name", "") or "No owner set"

        # Avatar on the left
        av = avatar(name[0], palette=p)

        # Profile name text
        name_text = build_text(p, name, is_primary=True,
                               weight=ft.FontWeight.BOLD, size=16,
                               overflow=ft.TextOverflow.ELLIPSIS, max_lines=1)

        # Owner row with person icon
        owner_row = ft.Row(
            controls=[
                ft.Icon(ft.Icons.PERSON_OUTLINE_ROUNDED, size=14, color=p["muted"]),
                ft.Text(f"Owner: {owner}", size=13, color=p["muted"]),
            ],
            spacing=2,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        # Middle expanding column
        middle = ft.Column(
            controls=[name_text, owner_row],
            spacing=2,
            expand=True,
        )

        # Edit button (circle, primary_tint)
        edit_btn = ft.IconButton(
            icon=ft.Icons.EDIT_OUTLINED,
            tooltip="Edit profile",
            icon_size=18,
            on_click=lambda e, prof=pr: _edit_dialog(prof),
            style=ft.ButtonStyle(
                bgcolor=p["soft"],
                color=p["primary"],
                shape=ft.CircleBorder(),
            ),
            width=36, height=36,
        )

        # Delete button (circle, danger_tint)
        delete_btn = ft.IconButton(
            icon=ft.Icons.DELETE_OUTLINE,
            tooltip="Delete profile",
            icon_size=18,
            on_click=lambda e, prof=pr: _delete_dialog(prof),
            style=ft.ButtonStyle(
                bgcolor=p["danger_soft"],
                color=p["danger"],
                shape=ft.CircleBorder(),
            ),
            width=36, height=36,
        )

        # Buttons row on the right
        buttons = ft.Row(
            controls=[edit_btn, delete_btn],
            spacing=8,
            tight=True,
            alignment=ft.MainAxisAlignment.END,
        )

        # Row: avatar | middle | buttons
        row_content = ft.Row(
            controls=[av, middle, buttons],
            alignment=ft.MainAxisAlignment.START,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=12,
        )

        # Tile opens profile on click; edit/delete have their own handlers
        return make_tile_container(
            p,
            row_content,
            on_click=lambda _, n=name: _open_profile(n),
            enabled=True,
        )

    def _rebuild_list():
        cards_col.controls.clear()
        for pr in list_profiles():
            cards_col.controls.append(_make_card(pr))
        page.update()

    def _edit_dialog(profile):
        profile_id = profile["id"]
        old_name = profile["profile_name"]
        old_owner = profile.get("owner_name", "") or ""
        name_field = ft.TextField(label="Profile name", value=old_name)
        owner_field = ft.TextField(label="Owner's name", value=old_owner)

        def _save(_):
            n = (name_field.value or "").strip()
            o = (owner_field.value or "").strip()
            name_field.error_text = None
            owner_field.error_text = None
            if not n:
                name_field.error_text = "Required"
            if not o:
                owner_field.error_text = "Required"
            if name_field.error_text or owner_field.error_text:
                page.update()
                return
            try:
                update_profile(profile_id, n, o)
            except ValueError as err:
                name_field.error_text = str(err)
                page.update()
                return
            page.pop_dialog()
            if page.state.get("profile") == old_name:
                page.state["profile"] = n
            _rebuild_list()
            page.show_dialog(ft.SnackBar(content=ft.Text("Profile updated"), duration=2000))
            page.update()

        def _cancel(_):
            page.pop_dialog()

        dialog = ft.AlertDialog(
            title=ft.Text("Edit profile"),
            content=ft.Column(controls=[name_field, owner_field], spacing=12, tight=True),
            on_dismiss=lambda _: None,
            actions=[
                ft.TextButton("Cancel", on_click=_cancel),
                ft.TextButton("Save", on_click=_save),
            ],
        )
        page.show_dialog(dialog)

    def _delete_dialog(profile):
        profile_id = profile["id"]
        name = profile["profile_name"]
        p = get_palette(is_dark_mode(page))

        # Icon badge: round 40x40 circle with light red tint and red trash icon
        icon_badge = ft.Container(
            width=40,
            height=40,
            border_radius=20,
            bgcolor=p["surface"],
            alignment=ft.Alignment(0, 0),
            content=ft.Icon(ft.Icons.DELETE_OUTLINE, color=p["primary"], size=20),
        )

        # Warning box with light red background, thin red border, rounded corners
        warning_box = ft.Container(
            padding=16,
            border_radius=8,
            bgcolor=p["surface"],
            border=ft.Border.all(1, p["primary"]),
            content=ft.Text(
                "Everything in this profile will be deleted.",
                color=p["text"],
                size=14,
            ),
        )

        def _confirm(_):
            delete_profile(profile_id)
            page.pop_dialog()
            if page.state.get("profile") == name:
                page.state.pop("profile", None)
            remaining = list_profiles()
            if not remaining:
                page.run_task(page.push_route, CREATE_ROUTE)
            else:
                _rebuild_list()
            page.show_dialog(ft.SnackBar(content=ft.Text("Profile deleted"), duration=2000))
            page.update()

        def _cancel(_):
            page.pop_dialog()

        # "Yes, delete" - solid red button with white bold text, full width
        yes_btn = ft.Button(
            "Yes, delete",
            style=ft.ButtonStyle(
                bgcolor=p["primary"],
                color=p["on_primary"],
                shape=ft.RoundedRectangleBorder(radius=8),
            ),
            on_click=_confirm,
            height=44,
        )

        # "Keep profile" - outlined button, thin grey border, theme-aware text
        keep_btn = ft.OutlinedButton(
            "Keep profile",
            style=ft.ButtonStyle(
                color=p["text"],
                side=ft.BorderSide(1, p["border"]),
                shape=ft.RoundedRectangleBorder(radius=8),
            ),
            on_click=_cancel,
            height=44,
        )

        dialog = ft.AlertDialog(
            modal=True,
            content=ft.Container(
                width=320,
                content=ft.Column(
                    controls=[
                        ft.Container(
                            content=icon_badge,
                            alignment=ft.Alignment(0, 0),
                            padding=ft.Padding.only(top=8, bottom=8),
                        ),
                        ft.Text(
                            "Delete this profile?",
                            text_align=ft.TextAlign.CENTER,
                            size=20,
                            weight=ft.FontWeight.W_600,
                            color=p["text"],
                        ),
                        ft.Container(
                            content=ft.Column(
                                controls=[
                                    ft.Text(
                                        name,
                                        size=16,
                                        color=p["text"],
                                        text_align=ft.TextAlign.CENTER,
                                    ),
                                    ft.Container(height=8),
                                    warning_box,
                                    ft.Container(height=14),
                                    ft.Column(
                                        controls=[yes_btn, keep_btn],
                                        spacing=8,
                                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                                    ),
                                ],
                                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                            padding=ft.Padding.only(top=12, bottom=4),
                        ),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    tight=True,
                ),
            ),
            actions=[],
            shape=ft.RoundedRectangleBorder(radius=16),
            bgcolor=p["surface"],
        )
        page.show_dialog(dialog)

    _rebuild_list()

    count = len(list_profiles())
    header = page_header(
        "Profiles",
        "Choose a profile to continue",
        chip_text=f"{count} profile(s)",
        palette=p,
    )
    return ft.Column(
        controls=[
            header,
            cards_col,
            primary_button(
                "Add profile",
                ft.Icons.ADD_ROUNDED,
                lambda _: page.run_task(page.push_route, CREATE_ROUTE),
                palette=p,
            ),
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
    )


def build_view(page: ft.Page, route: str) -> ft.View:
    return ft.View(
        route=route,
        controls=[
            app_bar("BillBox", page,
                    actions=[
                        ft.Container(
                            content=ft.IconButton(
                                icon=ft.Icons.CLOUD_UPLOAD_OUTLINED,
                                tooltip="Backup and settings",
                                on_click=lambda e: ([page.state.update({"settings_from":"/profiles"}), page.navigate("/settings")]),
                                icon_color=ft.Colors.TEAL,
                            ),
                            padding=ft.Padding.only(right=36),
                            width=76,
                            height=48,
                        )
                    ]),
            ft.SafeArea(expand=True, content=ft.Container(padding=24, content=build_content(page))),
        ],
    )
