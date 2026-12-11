"""Settings page for BillBox.

Provides Backup/Restore for the database and Appearance theme options.
Registered route: /settings
"""

import flet as ft
from datetime import datetime

from backup import backup_database, restore_database, backup_filename
from db import get_db_path, ensure_initialized
from theme import get_palette, is_dark_mode

ROUTE = "/settings"


def build_view(page: ft.Page, route: str) -> ft.Column:
    """Build the Settings page UI."""

    # Track last backup date in page storage so we don't lose it between renders
    if not hasattr(page, "_last_backup_date"):
        page._last_backup_date = None

    # -----------------------------------------------------------------------
    # UI helpers
    # -----------------------------------------------------------------------

    def show_snack(msg: str):
        """Show a snackbar at the bottom of the page."""
        page.snack_bar = ft.SnackBar(ft.Text(msg), open=True)
        page.update()

    def navigate_to_profile_list(e):
        """Navigate back to the profile list page."""
        page.navigate("/")

    # -----------------------------------------------------------------------
    # "Back up data" tile handler
    # -----------------------------------------------------------------------

    def handle_backup_click(e):
        """Open file picker to save the backup."""

        def on_save_result(e: ft.FilePickerResultEvent):
            if e.path:
                # Call backup logic
                result = backup_database(e.path)
                if result["ok"]:
                    # Update last backup date
                    page._last_backup_date = datetime.now().strftime("%Y-%m-%d")
                    # Find the subtitle and update it
                    for ctrl in page.controls:
                        if isinstance(ctrl, ft.Column):
                            for tile in ctrl.controls:
                                if isinstance(tile, ft.Row) and len(tile.controls) >= 2:
                                    # Check if this is the "Back up data" row
                                    if (len(tile.controls[0].controls) >= 2 and
                                            hasattr(tile.controls[0].controls[1], '_control_content') and
                                            "Last backup" in str(tile.controls[0].controls[1]._control_content)):
                                        tile.controls[0].controls[1].value = f"Last backup: {page._last_backup_date}"
                                        tile.controls[0].controls[1].update()
                                        break
                                elif isinstance(tile, ft.Container) and len(tile.content.controls) >= 2:
                                    for inner_row in tile.content.controls:
                                        if isinstance(inner_row, ft.Row) and len(inner_row.controls) >= 2:
                                            if (len(inner_row.controls[0].controls) >= 2 and
                                                hasattr(inner_row.controls[0].controls[1], '_control_content') and
                                                "Last backup" in str(inner_row.controls[0].controls[1]._control_content)):
                                                inner_row.controls[0].controls[1].value = f"Last backup: {page._last_backup_date}"
                                                inner_row.controls[0].controls[1].update()
                                                break
                    show_snack("Backup saved")
                else:
                    show_snack(f"Couldn't save the backup. {result['error']}")
            else:
                show_snack("Backup cancelled")

        page.file_picker.save_file(
            dialog_title="Save Backup",
            file_name=backup_filename(),
        )

        # Attach result handler after creating the picker
        page.file_picker.on_result = on_save_result

    # -----------------------------------------------------------------------
    # "Restore from backup" tile handler
    # -----------------------------------------------------------------------

    def handle_restore_click(e):
        """Open file picker to select a backup and restore it."""

        def on_pick_result(e: ft.FilePickerResultEvent):
            if not e.files:
                show_snack("No file selected")
                return

            src_path = e.files[0].path
            if not src_path:
                return

            # Show confirmation dialog same style as profile delete dialog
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

        # File picker: only allow .db extension
        page.file_picker.on_result = on_pick_result
        page.file_picker.pick_files(
            dialog_title="Select Backup File",
            allowed_extensions=["db"],
        )

    def do_restore(src_path: str):
        """Perform the restore after confirmation."""
        result = restore_database(src_path)
        if result["ok"]:
            show_snack("Backup restored")
            # Refresh the profile list page so restored profiles show
            page.navigate("/")
            page.update()
        else:
            # Show the matching error message
            show_snack(result["error"] or "That file isn't a BillBox backup.")

    # -----------------------------------------------------------------------
    # "Theme" row handler
    # -----------------------------------------------------------------------

    def handle_theme_click(e):
        """Show snackbar that theme switcher is coming soon."""
        show_snackbar("Coming soon")

    def show_snackbar(msg: str):
        """Show a snackbar at the bottom of the page."""
        page.snack_bar = ft.SnackBar(ft.Text(msg), open=True)
        page.update()

    # -----------------------------------------------------------------------
    # Build the page
    # -----------------------------------------------------------------------

    # App bar
    app_bar = ft.AppBar(
        title=ft.Text("Settings", size=20, weight=ft.FontWeight.W_600),
        leading=ft.IconButton(
            icon=ft.Icons.ARROW_BACK,
            icon_color=ft.Colors.ON_SURFACE,
            tooltip="Back",
            on_click=lambda e: navigate_to_profile_list(),
        ),
        center_title=False,
        bgcolor=ft.Colors.SURFACE,
    )

    # Theme mode selector - check current theme
    current_theme = getattr(page, "theme_mode", ft.ThemeMode.LIGHT)
    theme_dropdown = ft.Dropdown(
        options=[
            ft.dropdown.Option("Light", "light"),
            ft.dropdown.Option("Dark", "dark"),
            ft.dropdown.Option("System", "system"),
        ],
        value=current_theme.name if hasattr(current_theme, "name") else current_theme,
        on_change=lambda e: set_theme(e.control.value),
        width=150,
    )

    def set_theme(theme_name: str):
        """Apply the selected theme mode."""
        if theme_name == "light":
            page.theme_mode = ft.ThemeMode.LIGHT
        elif theme_name == "dark":
            page.theme_mode = ft.ThemeMode.DARK
        elif theme_name == "system":
            page.theme_mode = ft.ThemeMode.SYSTEM
        page.update()

    # -----------------------------------------------------------------------
    # "Back up data" row
    # -----------------------------------------------------------------------

    last_backup_text = (
        f"Last backup: {page._last_backup_date}"
        if page._last_backup_date
        else "Last backup: never"
    )

    backup_tile = ft.Container(
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.CLOUD_UPLOAD_OUTLINED, size=20, color=ft.Colors.TEAL),
                ft.Column(
                    controls=[
                        ft.Text("Back up data", size=15, weight=ft.FontWeight.W_600),
                        ft.Text(
                            f"Last backup: {page._last_backup_date}" if page._last_backup_date else "Last backup: never",
                            size=12,
                            color=ft.Colors.MUTED,
                        ),
                    ],
                    spacing=0,
                    tight=True,
                ),
                ft.Icon(ft.Icons.CHEVRON_RIGHT, size=16, color=ft.Colors.MUTED),
            ],
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        on_click=handle_backup_click,
        ink=True,
    )

    # -----------------------------------------------------------------------
    # "Restore from backup" row
    # -----------------------------------------------------------------------

    restore_tile = ft.Container(
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.CLOUD_DOWNLOAD_OUTLINED, size=20, color=ft.Colors.TEAL),
                ft.Column(
                    controls=[
                        ft.Text("Restore from backup", size=15, weight=ft.FontWeight.W_600),
                        ft.Text(
                            "Replaces current data",
                            size=12,
                            color=ft.Colors.MUTED,
                        ),
                    ],
                    spacing=0,
                    tight=True,
                ),
                ft.Icon(ft.Icons.CHEVRON_RIGHT, size=16, color=ft.Colors.MUTED),
            ],
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        on_click=handle_restore_click,
        ink=True,
    )

    # -----------------------------------------------------------------------
    # "Theme" row
    # -----------------------------------------------------------------------

    theme_tile = ft.Container(
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.PALETTE, size=20, color=ft.Colors.TEAL),
                ft.Column(
                    controls=[
                        ft.Text("Theme", size=15, weight=ft.FontWeight.W_600),
                        ft.Dropdown(
                            options=[
                                ft.dropdown.Option("Light", "light"),
                                ft.dropdown.Option("Dark", "dark"),
                                ft.dropdown.Option("System", "system"),
                            ],
                            value=current_theme.name
                            if hasattr(current_theme, "name")
                            else str(current_theme),
                            on_change=lambda e: set_theme(e.control.value),
                            width=120,
                        ),
                    ],
                    spacing=0,
                    tight=True,
                ),
                ft.Icon(ft.Icons.CHEVRON_RIGHT, size=16, color=ft.Colors.MUTED),
            ],
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        on_click=handle_theme_click,
        ink=True,
    )

    # -----------------------------------------------------------------------
    # Layout
    # -----------------------------------------------------------------------

    data_section = ft.Text(
        "Data",
        size=14,
        color=ft.Colors.MUTED,
        weight=ft.FontWeight.W_500,
    )

    appearance_section = ft.Text(
        "Appearance",
        size=14,
        color=ft.Colors.MUTED,
        weight=ft.FontWeight.W_500,
    )

    # Left-aligned content container - use a Column with left alignment
    # and explicit padding to match the app's style
    body = ft.Column(
        controls=[
            ft.Container(content=data_section, padding=ft.padding.only(left=16, top=16)),
            ft.Container(content=backup_tile, padding=ft.padding.only(left=16, bottom=8)),
            ft.Container(content=restore_tile, padding=ft.padding.only(left=16, bottom=8)),
            ft.Container(content=appearance_section, padding=ft.padding.only(left=16, top=24, bottom=8)),
            ft.Container(content=theme_tile, padding=ft.padding.only(left=16)),
        ],
        scroll=ft.ScrollMode.ADAPTIVE,
        expand=True,
    )

    return ft.Column(controls=[app_bar, body])
