"""Settings page for BillBox.

Provides Backup/Restore for the database and Appearance theme options.
Registered route: /settings
"""

import flet as ft
from datetime import datetime
from typing import Any

from backup import backup_database, restore_database, backup_filename
from db import get_db_path, ensure_initialized
from theme import get_colors, get_palette, is_dark_mode, build_text, make_tile_container, TextSize
from components import app_bar, back_button

ROUTE = "/settings"


def build_content(page: ft.Page) -> ft.Column:
    p = get_palette(is_dark_mode(page))
    text_color = p["text"]
    muted_color = p["muted"]
    primary_color = p["primary"]

    if not hasattr(page, "_last_backup_date"):
        page._last_backup_date = None

    def show_snack(msg: str):
        page.snack_bar = ft.SnackBar(ft.Text(msg), open=True)
        page.update()

    def handle_backup_click(e):
        def on_save_result(e: ft.FilePickerResultEvent):
            if e.path:
                result = backup_database(e.path)
                if result["ok"]:
                    page._last_backup_date = datetime.now().strftime("%Y-%m-%d")
                    show_snack("Backup saved")
                    page.views.clear()
                    page.views.append(build_view(page, ROUTE))
                    page.update()
                else:
                    show_snack(f"Couldn't save the backup. {result['error']}")
            else:
                show_snack("Backup cancelled")

        page.file_picker.save_file(
            dialog_title="Save Backup",
            file_name=backup_filename(),
        )
        page.file_picker.on_result = on_save_result

    def handle_restore_click(e):
        def on_pick_result(e: ft.FilePickerResultEvent):
            if not e.files:
                show_snack("No file selected")
                return
            src_path = e.files[0].path
            if not src_path:
                return

            dlg = ft.AlertDialog(
                title=ft.Text("Restore this backup?"),
                content=ft.Text(
                    "This replaces all current data in BillBox. A safety copy of your current data is saved first.",
                    selectable=True,
                ),
                actions=[
                    ft.TextButton("Yes, restore", on_click=lambda _: do_restore(src_path)),
                    ft.TextButton("Cancel", on_click=lambda _: page.close(dlg)),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )
            page.open(dlg)

        page.file_picker.on_result = on_pick_result
        page.file_picker.pick_files(
            dialog_title="Select Backup File",
            allowed_extensions=["db"],
        )

    def do_restore(src_path: str):
        result = restore_database(src_path)
        if result["ok"]:
            show_snack("Backup restored")
            page.navigate("/")
            page.update()
        else:
            show_snack(result["error"] or "That file isn't a BillBox backup.")

    def handle_theme_click(e):
        # Open theme selection dialog
        icon_badge = ft.Container(
            width=40,
            height=40,
            border_radius=20,
            bgcolor=p["soft"],
            alignment=ft.Alignment(0, 0),
            content=ft.Icon(ft.Icons.PALETTE_OUTLINED, color=primary_color, size=20),
        )

        current_mode = getattr(page, "theme_mode", ft.ThemeMode.SYSTEM)
        current_str = "System"
        if current_mode == ft.ThemeMode.LIGHT:
            current_str = "Light"
        elif current_mode == ft.ThemeMode.DARK:
            current_str = "Dark"

        radio_group = ft.RadioGroup(
            value=current_str,
            content=ft.Column(
                controls=[
                    ft.Radio(value="System", label="System"),
                    ft.Radio(value="Light", label="Light"),
                    ft.Radio(value="Dark", label="Dark"),
                ],
                spacing=8,
                tight=True,
            ),
        )

        def _confirm(_):
            val = radio_group.value
            if val == "Light":
                page.theme_mode = ft.ThemeMode.LIGHT
            elif val == "Dark":
                page.theme_mode = ft.ThemeMode.DARK
            else:
                page.theme_mode = ft.ThemeMode.SYSTEM
            page.pop_dialog()
            page.views.clear()
            page.views.append(build_view(page, ROUTE))
            page.update()

        def _cancel(_):
            page.pop_dialog()

        yes_btn = ft.Button(
            "Apply",
            style=ft.ButtonStyle(
                bgcolor=p["primary"],
                color=p["on_primary"],
                shape=ft.RoundedRectangleBorder(radius=8),
            ),
            on_click=_confirm,
            height=44,
        )

        cancel_btn = ft.OutlinedButton(
            "Cancel",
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
                            "Choose theme",
                            text_align=ft.TextAlign.CENTER,
                            size=20,
                            weight=ft.FontWeight.W_600,
                            color=text_color,
                        ),
                        ft.Container(height=12),
                        radio_group,
                        ft.Container(height=16),
                        ft.Column(
                            controls=[yes_btn, cancel_btn],
                            spacing=8,
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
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

    # Tiles content
    last_backup_text = (
        f"Last backup: {page._last_backup_date}"
        if page._last_backup_date
        else "Last backup: never"
    )

    backup_content = ft.Row(
        controls=[
            ft.Icon(ft.Icons.CLOUD_UPLOAD_OUTLINED, size=24, color=primary_color),
            ft.Column(
                controls=[
                    ft.Text("Back up data", size=TextSize.LABEL, weight=ft.FontWeight.W_600, color=text_color),
                    ft.Text(last_backup_text, size=TextSize.BODY, color=muted_color),
                ],
                spacing=2,
                expand=True,
            ),
            ft.Icon(ft.Icons.CHEVRON_RIGHT, size=18, color=muted_color),
        ],
        spacing=12,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    restore_content = ft.Row(
        controls=[
            ft.Icon(ft.Icons.CLOUD_DOWNLOAD_OUTLINED, size=24, color=primary_color),
            ft.Column(
                controls=[
                    ft.Text("Restore from backup", size=TextSize.LABEL, weight=ft.FontWeight.W_600, color=text_color),
                    ft.Text("Replaces current data", size=TextSize.BODY, color=muted_color),
                ],
                spacing=2,
                expand=True,
            ),
            ft.Icon(ft.Icons.CHEVRON_RIGHT, size=18, color=muted_color),
        ],
        spacing=12,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    current_mode = getattr(page, "theme_mode", ft.ThemeMode.SYSTEM)
    theme_str = "System"
    if current_mode == ft.ThemeMode.LIGHT:
        theme_str = "Light"
    elif current_mode == ft.ThemeMode.DARK:
        theme_str = "Dark"

    theme_content = ft.Row(
        controls=[
            ft.Icon(ft.Icons.PALETTE_OUTLINED, size=24, color=primary_color),
            ft.Column(
                controls=[
                    ft.Text("Theme", size=TextSize.LABEL, weight=ft.FontWeight.W_600, color=text_color),
                    ft.Text(f"Light, dark or system ({theme_str})", size=TextSize.BODY, color=muted_color),
                ],
                spacing=2,
                expand=True,
            ),
            ft.Icon(ft.Icons.CHEVRON_RIGHT, size=18, color=muted_color),
        ],
        spacing=12,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    backup_tile = make_tile_container(p, backup_content, on_click=handle_backup_click)
    restore_tile = make_tile_container(p, restore_content, on_click=handle_restore_click)
    theme_tile = make_tile_container(p, theme_content, on_click=handle_theme_click)

    data_section = ft.Text("Data", size=TextSize.BODY, color=muted_color, weight=ft.FontWeight.W_500)
    appearance_section = ft.Text("Appearance", size=TextSize.BODY, color=muted_color, weight=ft.FontWeight.W_500)

    return ft.Column(
        controls=[
            data_section,
            backup_tile,
            restore_tile,
            ft.Container(height=8),
            appearance_section,
            theme_tile,
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
    )


def build_view(page: ft.Page, route: str) -> ft.View:
    p = get_palette(is_dark_mode(page))
    return ft.View(
        route=route,
        controls=[
            app_bar(
                "Settings",
                page,
                leading=back_button(lambda _: page.navigate("/"), page),
            ),
            ft.SafeArea(expand=True, content=ft.Container(padding=24, content=build_content(page))),
        ],
    )
