"""Settings page for BillBox.

Provides Backup/Restore for the database.
Registered route: /settings
"""

import asyncio
import json
from datetime import datetime
import os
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
                
                # After restore, route correctly based on profiles presence
                from db import list_profiles
                target = "/profiles" if list_profiles() else "/profile/create"
                page.navigate(target)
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
        ],
        spacing=12,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    backup_tile = make_tile_container(p, backup_content, on_click=lambda e: page.run_task(backup_flow))
    restore_tile = make_tile_container(p, restore_content, on_click=lambda e: page.run_task(restore_flow))
    # ---- Database location card ---
    from db import get_db_path, get_db_dir, _save_config, _load_config, app_data_dir
    import shutil
    from pathlib import Path
    import sys

    current_db_dir = get_db_dir()
    current_db_path = Path(get_db_path())
    
    # Use a reactive approach for the message: make it a control that can be updated.
    db_message_control = ft.Text(size=TextSize.BODY, color=primary_color)
    
    # Check if current db is already in a custom folder
    default_dir = Path(app_data_dir())
    if current_db_dir != default_dir and current_db_dir.exists():
        db_message_control.value = "Database is stored in a custom folder."

    # Directory picker for choosing a new folder
    if not hasattr(page, "_dir_picker"):
        page._dir_picker = ft.FilePicker()
        page.services.append(page._dir_picker)
    dir_picker = page._dir_picker

    async def choose_folder(e=None):
        # Android: check for MANAGE_EXTERNAL_STORAGE permission
        if page.platform == ft.PagePlatform.ANDROID:
            try:
                import flet_permission_handler as fph
            except ImportError:
                fph = None
            
            if fph is not None:
                ph = fph.PermissionHandler()
                try:
                    perm_status = await ph.get_status(fph.Permission.MANAGE_EXTERNAL_STORAGE)
                except Exception:
                    perm_status = fph.PermissionStatus.GRANTED
                if perm_status != fph.PermissionStatus.GRANTED:
                    # Show dialog asking for all-files access
                    _denied = False
                    _event = asyncio.Event()

                    def on_cancel(_):
                        nonlocal _denied
                        _denied = True
                        page.pop_dialog()
                        _event.set()

                    def on_allow(_):
                        nonlocal _denied
                        _denied = False
                        page.pop_dialog()
                        # Request the permission (opens Android All files access screen)
                        async def _req():
                            try:
                                await ph.request(fph.Permission.MANAGE_EXTERNAL_STORAGE)
                            except Exception:
                                pass
                            await asyncio.sleep(0.5)
                            try:
                                new_status = await ph.get_status(fph.Permission.MANAGE_EXTERNAL_STORAGE)
                            except Exception:
                                new_status = fph.PermissionStatus.GRANTED
                            if new_status == fph.PermissionStatus.GRANTED:
                                _event.set()
                            else:
                                db_message_control.value = (
                                    "BillBox needs All files access to keep its database in a "
                                    "folder you choose, for example a synced folder. Nothing is "
                                    "sent over the network. Using default location."
                                )
                                db_message_control.color = "red"
                                page.update()
                                _event.set()
                        page.run_task(_req)

                    dlg = ft.AlertDialog(
                        title=ft.Text("All files access required"),
                        content=ft.Text(
                            "BillBox needs All files access to keep its database in a "
                            "folder you choose, for example a synced folder. Nothing is "
                            "sent over the network."
                        ),
                        actions=[
                            ft.TextButton("Cancel", on_click=on_cancel),
                            ft.TextButton("Allow", on_click=on_allow),
                        ],
                        actions_alignment=ft.MainAxisAlignment.END,
                    )
                    page.show_dialog(dlg)
                    page.update()

                    await _event.wait()

                    if _denied:
                        db_message_control.value = "Database folder access denied. Using default location."
                        db_message_control.color = "red"
                        page.update()
                        return

                    # Check final permission state
                    try:
                        final_status = await ph.get_status(fph.Permission.MANAGE_EXTERNAL_STORAGE)
                    except Exception:
                        final_status = fph.PermissionStatus.GRANTED
                    if final_status != fph.PermissionStatus.GRANTED:
                        # If permanently denied, offer open settings button
                        _settings_btn = ft.OutlinedButton(
                            "Open app settings",
                            on_click=lambda _: (
                                ph.open_app_settings(),
                                page.update(),
                            ),
                        )
                        dlg_settings = ft.AlertDialog(
                            title=ft.Text("Permission permanently denied"),
                            content=ft.Text(
                                "Please tap 'Open app settings' to grant All files access so BillBox can store your database in your chosen folder."
                            ),
                            actions=[_settings_btn],
                            actions_alignment=ft.MainAxisAlignment.END,
                        )
                        page.show_dialog(dlg_settings)
                        page.update()
                        return

        # Open directory picker
        result = await page.run_task(dir_picker.get_directory_path, dialog_title="Choose database folder")
        if not result:
            return
        chosen_folder = Path(result)
        chosen_folder.mkdir(parents=True, exist_ok=True)

        # Check if billbox.db already exists in the chosen folder
        chosen_db = chosen_folder / "billbox.db"
        if chosen_db.exists():
            db_message_control.value = f"Using existing billbox.db in {chosen_folder}. (Restore the app to apply changes.)"
            db_message_control.color = primary_color
            config = _load_config() or {}
            config["db_folder"] = str(chosen_folder)
            _save_config(config)
            import db
            db._DB_PATH = str(chosen_db)
            from db import list_profiles
            target = "/profiles" if list_profiles() else "/profile/create"
            page.navigate(target)
        else:
            try:
                shutil.copy2(str(current_db_path), str(chosen_db))
                db_message_control.value = f"Database copied to {chosen_folder}. (Restore the app to apply changes.)"
                db_message_control.color = primary_color
                config = _load_config() or {}
                config["db_folder"] = str(chosen_folder)
                _save_config(config)
                import db
                db._DB_PATH = str(chosen_db)
                from db import list_profiles
                target = "/profiles" if list_profiles() else "/profile/create"
                page.navigate(target)
            except Exception as ex:
                db_message_control.value = f"Failed to copy database: {str(ex)}"
                db_message_control.color = "red"
        page.update()

    async def use_default(e=None):
        # Reset to default path
        config = _load_config() or {}
        config.pop("db_folder", None)
        _save_config(config)
        db_message_control.value = "Using default database location."
        db_message_control.color = primary_color
        page.update()

    # Create the card as requested
    db_location_content = ft.Column(
        controls=[
            ft.Text("Database location", size=TextSize.LABEL, weight=ft.FontWeight.W_600, color=text_color),
            ft.Text(
                str(current_db_dir),
                size=12,
                color=muted_color,
                selectable=True,
                no_wrap=False,
            ),
            ft.Row(
                controls=[
                    ft.FilledButton("Choose folder", on_click=choose_folder),
                    ft.OutlinedButton("Use default", on_click=use_default),
                ],
                wrap=True,
                spacing=8,
            ),
            db_message_control,
        ],
        spacing=8,
    )

    db_location_tile = make_tile_container(p, db_location_content, on_click=lambda e: None)


    data_section = ft.Text("Data", size=TextSize.BODY, color=muted_color, weight=ft.FontWeight.W_500)


    # Determine where to return on Back
    # Check if we came from create_profile (stored in page state)
    from_route = page.state.get("settings_from")
    if not from_route:
        from db import list_profiles
        has_profiles = bool(list_profiles())
        from_route = "/profiles" if has_profiles else "/profile/create"
    
    def _go_back(_=None):
        # Navigate back to where we came from
        page.navigate(from_route)

    back_row = back_button(_go_back, page, full_width=True)
    # Column spacing already adds 12px; add 12 more for a 24px gap after the Restore card.
    back_row.margin = ft.Margin.only(top=12)

    return ft.Column(
        controls=[
            data_section,
            backup_tile,
            restore_tile,
            db_location_tile,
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
