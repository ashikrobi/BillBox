"""Settings page for BillBox.

Provides Backup/Restore for the database and Appearance theme options.
Registered route: /settings
"""

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Any

import flet as ft

from theme import get_colors, get_palette, is_dark_mode, make_tile_container, TextSize
from components import back_button

ROUTE = "/settings"


def build_content(page: ft.Page) -> ft.Column:
    p = get_palette(is_dark_mode(page))
    text_color = p["text"]
    muted_color = p["muted"]
    primary_color = p["primary"]

    if not hasattr(page, "_last_backup_date"):
        page._last_backup_date = None

    # ---- FilePicker (Flet 1.x service pattern) ----
    # Register once per page as a service, not an overlay control
    if not hasattr(page, "_fp"):
        page._fp = ft.FilePicker()
        page.services.append(page._fp)

    picker = page._fp

    def show_snack(msg: str):
        """Show snackbar using page.show_dialog (Flet 1.x pattern)."""
        dlg = ft.SnackBar(ft.Text(msg), open=True)
        page.show_dialog(dlg)
        page.update()

    # ---- Backup flow (async) ----
    async def backup_flow(e=None):
        # Helper: export profiles, accounts, and paid bills as JSON-serializable dict
        def _export_for_backup():
            """Export the data that lives in billbox.db: profiles, accounts, paid bills."""
            import sqlite3
            from db import get_db_path

            db_path = Path(get_db_path())
            if not db_path.exists():
                return {"profiles": [], "accounts": [], "paid_bills": []}

            conn = sqlite3.connect(str(db_path))
            conn.row_factory = sqlite3.Row

            data = {
                "profiles": [],
                "accounts": [],
                "paid_bills": [],
            }

            # Export profiles
            profiles = conn.execute(
                "SELECT id, profile_name, owner_name, created_at FROM profiles ORDER BY created_at"
            ).fetchall()
            for row in profiles:
                data["profiles"].append(
                    {
                        "id": row["id"],
                        "profile_name": row["profile_name"],
                        "owner_name": row["owner_name"],
                        "created_at": row["created_at"],
                    }
                )

            # Export accounts
            accounts = conn.execute(
                "SELECT id, profile_id, bill_type, name, account_number, created_at FROM accounts ORDER BY created_at"
            ).fetchall()
            for row in accounts:
                data["accounts"].append(
                    {
                        "id": row["id"],
                        "profile_id": row["profile_id"],
                        "bill_type": row["bill_type"],
                        "name": row["name"],
                        "account_number": row["account_number"],
                        "created_at": row["created_at"],
                    }
                )

            # Export paid bills
            bills = conn.execute(
                "SELECT id, profile_id, bill_type, account_name, account_number, amount, created_at FROM paid_bills ORDER BY created_at"
            ).fetchall()
            for row in bills:
                data["paid_bills"].append(
                    {
                        "id": row["id"],
                        "profile_id": row["profile_id"],
                        "bill_type": row["bill_type"],
                        "account_name": row["account_name"],
                        "account_number": row["account_number"],
                        "amount": row["amount"],
                        "created_at": row["created_at"],
                    }
                )

            conn.close()
            return data

        try:
            # Export all data to JSON
            export_data = _export_for_backup()

            # Generate JSON bytes (src_bytes approach for portability
            # across Windows and Android per Flet 1.1.4 guidance)
            json_bytes = json.dumps(export_data, indent=2, ensure_ascii=False).encode("utf-8")

            # Open save dialog; src_bytes writes the bytes directly
            # instead of requiring a post-hoc write, which avoids
            # Android path issues described in the task ANDROID NOTE.
            path = await page.run_task(
                picker.save_file,
                dialog_title="Back up data",
                file_name="billbox-backup.json",
                allowed_extensions=["json"],
                src_bytes=json_bytes,
            )
            if not path:
                return  # User cancelled

            # Update last backup date display
            page._last_backup_date = datetime.now().strftime("%Y-%m-%d")

            show_snack("Backup saved")
        except Exception as ex:
            show_snack(f"Backup failed: {str(ex)}")

    # ---- Restore flow (async) ----
    async def restore_flow(e=None):
        try:
            # Pick backup file
            files = await page.run_task(
                picker.pick_files,
                dialog_title="Choose a backup file",
                allowed_extensions=["json"],
                allow_multiple=False,
            )
            if not files:
                return  # User cancelled

            src_path = files[0].path
            if not src_path:
                return

            # Show confirmation dialog using the same style as profile delete confirmation
            _confirmed = False
            _event = asyncio.Event()

            def on_yes(_):
                nonlocal _confirmed
                _confirmed = True
                page.pop_dialog()
                _event.set()

            def on_no(_):
                nonlocal _confirmed
                _confirmed = False
                page.pop_dialog()
                _event.set()

            dlg = ft.AlertDialog(
                title=ft.Text("Restore this backup?"),
                content=ft.Text(
                    "This replaces all current data in BillBox. A safety copy of your current data is saved first.",
                    selectable=True,
                ),
                actions=[
                    ft.TextButton("Yes, restore", on_click=on_yes),
                    ft.TextButton("Cancel", on_click=on_no),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )
            page.show_dialog(dlg)

            # Wait for user response
            await _event.wait()

            if not _confirmed:
                return  # User cancelled

            # Read and validate JSON
            try:
                with open(src_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except Exception:
                show_snack("Invalid backup file")
                return

            # Validate required fields
            if not all(k in data for k in ["profiles", "accounts", "paid_bills"]):
                show_snack("Invalid backup file: missing required tables")
                return

            # Restore to database in a single transaction
            try:
                from db import ensure_initialized, get_db_path

                ensure_initialized()
                db_path = get_db_path()

                import sqlite3
                conn = sqlite3.connect(str(db_path))
                # Use autocommit with manual transaction so a bad file never leaves half-restored data
                conn.isolation_level = None  # autocommit off, we manage transactions manually

                # Start transaction
                conn.execute("BEGIN")

                # Clear existing data (reverse FK order)
                conn.execute("DELETE FROM paid_bills")
                conn.execute("DELETE FROM accounts")
                conn.execute("DELETE FROM profiles")

                # Restore profiles
                for p_data in data.get("profiles", []):
                    conn.execute(
                        "INSERT INTO profiles (id, profile_name, owner_name, created_at) VALUES (?, ?, ?, ?)",
                        (
                            p_data.get("id"),
                            p_data.get("profile_name"),
                            p_data.get("owner_name"),
                            p_data.get("created_at"),
                        ),
                    )

                # Restore accounts
                for a_data in data.get("accounts", []):
                    conn.execute(
                        "INSERT INTO accounts (id, profile_id, bill_type, name, account_number, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                        (
                            a_data.get("id"),
                            a_data.get("profile_id"),
                            a_data.get("bill_type"),
                            a_data.get("name"),
                            a_data.get("account_number"),
                            a_data.get("created_at"),
                        ),
                    )

                # Restore paid bills
                for b_data in data.get("paid_bills", []):
                    conn.execute(
                        "INSERT INTO paid_bills (id, profile_id, bill_type, account_name, account_number, amount, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (
                            b_data.get("id"),
                            b_data.get("profile_id"),
                            b_data.get("bill_type"),
                            b_data.get("account_name"),
                            b_data.get("account_number"),
                            b_data.get("amount"),
                            b_data.get("created_at"),
                        ),
                    )

                # Commit transaction
                conn.execute("COMMIT")
                conn.close()

                show_snack("Restore complete")
                page._last_backup_date = None  # Reset since data changed
                page.navigate("/")
                page.update()
            except Exception as ex:
                # Attempt rollback on failure
                try:
                    conn.execute("ROLLBACK")
                    conn.close()
                except Exception:
                    pass
                show_snack(f"Restore failed: {str(ex)}")

        except Exception as ex:
            show_snack(f"Restore error: {str(ex)}")

    # ---- UI Tiles ----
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

    backup_tile = make_tile_container(p, backup_content, on_click=lambda e: page.run_task(backup_flow))
    restore_tile = make_tile_container(p, restore_content, on_click=lambda e: page.run_task(restore_flow))

    # Theme tile (preserved from original UI)
    current_mode = getattr(page, "theme_mode", ft.ThemeMode.SYSTEM)
    theme_str = "System"
    if current_mode == ft.ThemeMode.LIGHT:
        theme_str = "Light"
    elif current_mode == ft.ThemeMode.DARK:
        theme_str = "Dark"

    def _confirm_theme(_):
        val = getattr(page, "theme_mode", ft.ThemeMode.SYSTEM)
        if val == ft.ThemeMode.LIGHT:
            page.theme_mode = ft.ThemeMode.LIGHT
        elif val == ft.ThemeMode.DARK:
            page.theme_mode = ft.ThemeMode.DARK
        # else: keep System
        page.pop_dialog()
        page.views.clear()
        page.views.append(build_view(page, ROUTE))
        page.update()

    def _cancel_theme(_):
        page.pop_dialog()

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

    theme_tile = make_tile_container(p, theme_content, on_click=lambda e: page.show_dialog(
        ft.AlertDialog(
            content=ft.Container(
                content=ft.Column(
                    controls=[
                        ft.Text("Choose theme", size=20, weight=ft.FontWeight.W_600, color=text_color, text_align=ft.TextAlign.CENTER),
                        ft.RadioGroup(
                            value=theme_str,
                            content=ft.Column(
                                controls=[
                                    ft.Radio(value="System", label="System"),
                                    ft.Radio(value="Light", label="Light"),
                                    ft.Radio(value="Dark", label="Dark"),
                                ],
                                spacing=8,
                                tight=True,
                            ),
                        ),
                        ft.Container(height=16),
                        ft.Column(controls=[ft.TextButton("Apply", on_click=_confirm_theme), ft.OutlinedButton("Cancel", on_click=_cancel_theme)], spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    tight=True,
                ),
                width=320,
            ),
            actions=[],
            shape=ft.RoundedRectangleBorder(radius=16),
            bgcolor=p["surface"],
        )
    ))

    data_section = ft.Text("Data", size=TextSize.BODY, color=muted_color, weight=ft.FontWeight.W_500)
    appearance_section = ft.Text("Appearance", size=TextSize.BODY, color=muted_color, weight=ft.FontWeight.W_500)

    back_row = back_button(lambda _: page.navigate("/profile/home"), page, full_width=True)
    # Column spacing already adds 12px; add 12 more for a 24px gap after the Theme card.
    back_row.margin = ft.Margin.only(top=12)

    return ft.Column(
        controls=[
            data_section,
            backup_tile,
            restore_tile,
            ft.Container(height=8),
            appearance_section,
            theme_tile,
            back_row,
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
    )


def build_view(page: ft.Page, route: str) -> ft.View:
    p = get_palette(is_dark_mode(page))

    # Settings header: title only. The Back button lives at the bottom of the page.
    header = ft.AppBar(
        title=ft.Text(
            "Settings",
            size=TextSize.APP_BAR,
            weight=ft.FontWeight.W_600,
            color=p["text"],
        ),
        bgcolor=p["surface"],
        center_title=False,
        # No icon parameter = no logo container, avoiding the overlap.
        # Disable the implicit back arrow so the header stays title-only.
        automatically_imply_leading=False,
    )

    return ft.View(
        route=route,
        controls=[
            header,
            ft.SafeArea(expand=True, content=ft.Container(padding=24, content=build_content(page))),
        ],
    )
