"""Shared bill page builder (Gas, Electricity, Internet) with multi-account selection and bill payment.

Users pick saved accounts, enter an amount for each, and save each as a
paid_bills row. The selection lives in page.state per bill type; leaving
the page resets it.
"""

import flet as ft
from datetime import datetime

from db import (
    add_account,
    add_paid_bill,
    delete_account,
    get_profile_by_name,
    list_accounts,
    update_account,
)
from theme import (
    build_accent_button,
    build_text,
    get_palette,
    is_dark_mode,
    make_bill_tile,
)
from components import app_bar, page_subtitle, back_button

PAY_BILL_ROUTE = "/pay-bill"
TILE_WIDTH = 170

BILL_CONFIG = {
    "gas": {
        "title": "Gas Bill",
        "icon": ft.Icons.LOCAL_FIRE_DEPARTMENT,
        "color": "primary",  # resolved later via theme.get_colors(page)
    },
    "electricity": {
        "title": "Electricity Bill",
        "icon": ft.Icons.BOLT,
        "color": "primary",  # resolved later via theme.get_colors(page)
    },
    "internet": {
        "title": "Internet Bill",
        "icon": ft.Icons.WIFI,
        "color": "primary",  # resolved later via theme.get_colors(page)
    },
}


def _initials(name: str) -> str:
    parts = (name or "").split()
    return "".join(p[0] for p in parts if p)[:2].upper() or "?"


def build_bill_page(page: ft.Page, route: str, bill_type: str) -> ft.View:
    """Shared bill page for Gas, Electricity, and Internet.

    Users pick saved accounts, enter an amount for each, and save each as a
    paid_bills row. The selection lives in page.state per bill type; leaving
    the page resets it.
    """
    config = BILL_CONFIG.get(bill_type, BILL_CONFIG["gas"])
    p = get_palette(is_dark_mode(page))
    state = page.state

    profile_name = state.get("profile", "")
    profile = get_profile_by_name(profile_name) if profile_name else None
    profile_id = profile["id"] if profile else None

    # Selected accounts: list of {name, account_number, amount_str, error}
    state_key = f"selected_{bill_type}_accounts"
    selected_accounts: list = state.setdefault(state_key, [])

    def _selected_nums() -> set:
        return {a["account_number"] for a in selected_accounts}

    def _snack(text: str):
        page.show_dialog(ft.SnackBar(content=ft.Text(text), duration=2000))

    # -------------------------------------------------------------------------
    # BACK BUTTON ACTION (same as old back arrow)
    # -------------------------------------------------------------------------
    def _go_back(_):
        try:
            page.pop_dialog()
        except Exception:
            pass
        state[state_key] = []
        page.run_task(page.push_route, PAY_BILL_ROUTE)

    # -------------------------------------------------------------------------
    # SELECTED ACCOUNTS SECTION (rebuilt whenever the selection changes)
    # -------------------------------------------------------------------------
    selected_host = ft.Column(spacing=6)

    def _build_selected_account_card(acc: dict) -> ft.Container:
        has_error = acc.get("error", False)
        amount_field = ft.TextField(
            value=acc.get("amount_str", ""),
            hint_text="Amount",
            width=90,
            text_align=ft.TextAlign.RIGHT,
            keyboard_type=ft.KeyboardType.NUMBER,
            input_filter=ft.InputFilter(regex_string=r"^\d*\.?\d{0,2}$", allow=True),
            dense=True,
            error="Enter an amount" if has_error else None,
            border_color=p["primary"] if has_error else p["border"],
        )
        def _on_amount_change(e):
            acc["amount_str"] = (e.control.value or "").strip()
            acc["error"] = False
            e.control.error = None
            e.control.border_color = p["border"]
            e.control.update()
        amount_field.on_change = _on_amount_change
        def _show_amount_error():
            acc["error"] = True
            amount_field.error = "Enter an amount"
            amount_field.border_color = p["primary"]
            amount_field.update()
        def _on_add(_):
            amount_str = (acc.get("amount_str") or "").strip()
            try:
                amount_val = float(amount_str)
            except ValueError:
                _show_amount_error()
                return
            if amount_val <= 0:
                _show_amount_error()
                return
            try:
                add_paid_bill(
                    profile_id=profile_id,
                    bill_type=bill_type,
                    account_name=acc["name"],
                    account_number=acc["account_number"],
                    amount=amount_val,
                    created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                )
            except ValueError as ve:
                _snack(str(ve))
                return
            selected_accounts[:] = [
                a for a in selected_accounts
                if a["account_number"] != acc["account_number"]
            ]
            refresh_selected_accounts_ui()
            _snack("Bill added")
        def _on_remove(_):
            selected_accounts[:] = [
                a for a in selected_accounts
                if a["account_number"] != acc["account_number"]
            ]
            refresh_selected_accounts_ui()
        return ft.Container(
            width=TILE_WIDTH,
            padding=ft.Padding.symmetric(vertical=8, horizontal=8),
            border=ft.Border.all(1, p["border"]),
            border_radius=12,
            bgcolor=p["surface"],
            content=ft.Column(
                spacing=4,
                controls=[
                    ft.Row(
                        spacing=6,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.CircleAvatar(
                                content=ft.Icon(config["icon"], color=p["surface"], size=14),
                                bgcolor=p[config["color"]],
                                radius=14,
                            ),
                            ft.Column(
                                spacing=1,
                                expand=True,
                                controls=[
                                    build_text(p, acc["name"], is_primary=True, weight=ft.FontWeight.W_500, size=13),
                                    build_text(p, acc["account_number"], is_primary=False, size=11),
                                ],
                            ),
                        ],
                    ),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        spacing=0,
                        controls=[
                            amount_field,
                            ft.IconButton(
                                icon=ft.Icons.ADD,
                                icon_color=p["primary"],
                                tooltip="Add bill",
                                on_click=_on_add,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.CLOSE,
                                icon_color=p["primary"],
                                tooltip="Remove selection",
                                on_click=_on_remove,
                            ),
                        ],
                    ),
                ],
            ),
        )

    def _selected_controls() -> list:
        if not selected_accounts:
            return []
        return [
            build_text(p, f"Selected accounts ({len(selected_accounts)})", is_primary=True, weight=ft.FontWeight.W_500, size=13),
            ft.Row(
                controls=[_build_selected_account_card(a) for a in selected_accounts],
                wrap=True,
                spacing=8,
                run_spacing=8,
            ),
        ]

    def refresh_selected_accounts_ui():
        state[state_key] = selected_accounts
        selected_host.controls = _selected_controls()
        try:
            selected_host.update()
        except RuntimeError:
            pass  # page not mounted yet; the controls are already set

    selected_host.controls = _selected_controls()

    # -------------------------------------------------------------------------
    # SAVED ACCOUNTS SHEET (tile: "Saved Account")
    # -------------------------------------------------------------------------
    def _open_saved_accounts_sheet():
        accounts_rows = list_accounts(profile_id, bill_type) if profile_id else []
        accounts = [dict(row) for row in accounts_rows]
        dialog_state = {
            "filtered_accounts": accounts,
            "search_visible": len(accounts) > 6,
        }
        list_col_ref = {"control": None}

        def _build_account_row(acc: dict) -> ft.Container:
            is_sel = acc["account_number"] in _selected_nums()
            def _toggle(_=None):
                page.pop_dialog()
                if is_sel:
                    _snack("Account already selected")
                    return
                if len(selected_accounts) >= 10:
                    _snack("Maximum 10 accounts selected")
                    return
                selected_accounts.append({
                    "name": acc["name"],
                    "account_number": acc["account_number"],
                    "amount_str": "",
                    "error": False,
                })
                refresh_selected_accounts_ui()
            return ft.Container(
                padding=ft.Padding.symmetric(vertical=10, horizontal=12),
                border_radius=12,
                bgcolor=(p["primary"] + "1A") if is_sel else None,
                border=ft.Border.all(1.5, p["primary"]) if is_sel else None,
                ink=True,
                on_click=_toggle,
                content=ft.Row(
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.CircleAvatar(
                            content=ft.Text(_initials(acc["name"]), color=p["surface"], weight=ft.FontWeight.BOLD, size=13),
                            bgcolor=p["primary"] if is_sel else p["muted"],
                            radius=18,
                        ),
                        ft.Column(
                            spacing=1,
                            expand=True,
                            controls=[
                                build_text(p, acc["name"], is_primary=True, weight=ft.FontWeight.W_500, size=15),
                                build_text(p, acc["account_number"], is_primary=False, size=12),
                            ],
                        ),
                        ft.Row(
                            spacing=0,
                            tight=True,
                            controls=[
                                ft.IconButton(
                                    icon=ft.Icons.EDIT_OUTLINED,
                                    icon_color=p["primary"],
                                    icon_size=20,
                                    tooltip="Edit account",
                                    on_click=lambda _: _ask_edit(acc),
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE,
                                    icon_color=p["primary"],
                                    icon_size=20,
                                    tooltip="Delete account",
                                    on_click=lambda _: _ask_delete(acc),
                                ),
                            ],
                        ),
                    ],
                ),
            )

        def _build_list() -> ft.Column:
            if not dialog_state["filtered_accounts"]:
                return ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=0,
                    controls=[
                        ft.Container(height=40),
                        ft.Icon(ft.Icons.ACCOUNT_CIRCLE_OUTLINED, size=44, color=p["muted"]),
                        ft.Container(height=12),
                        build_text(p, "No saved accounts yet", is_primary=True, weight=ft.FontWeight.W_500, size=16),
                        ft.Container(height=8),
                        build_text(p, f"Add your first {config['title'].lower()} account to get started", is_primary=False, size=14),
                        ft.Container(height=24),
                        build_accent_button("Add account", palette=p, on_click=lambda _: _switch_to_add_dialog()),
                    ],
                )
            return ft.Column(
                controls=[_build_account_row(a) for a in dialog_state["filtered_accounts"]],
                spacing=6,
                scroll=ft.ScrollMode.AUTO,
            )

        def _on_search(e):
            q = (e.control.value or "").strip().lower()
            if q:
                dialog_state["filtered_accounts"] = [
                    a for a in accounts
                    if q in a["name"].lower() or q in a["account_number"].lower()
                ]
            else:
                dialog_state["filtered_accounts"] = accounts
            if list_col_ref["control"]:
                list_col_ref["control"].controls = _build_list().controls
                list_col_ref["control"].update()

        def _build_dialog_content() -> ft.Column:
            controls = [
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=14, vertical=10),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            build_text(p, "Select account", is_primary=True, weight=ft.FontWeight.BOLD, size=20),
                            ft.IconButton(
                                icon=ft.Icons.CLOSE,
                                icon_color=p["muted"],
                                tooltip="Close",
                                on_click=lambda _: page.pop_dialog(),
                            ),
                        ],
                    ),
                )
            ]
            if dialog_state["search_visible"]:
                controls.append(
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=14),
                        content=ft.TextField(
                            label="Search accounts",
                            prefix_icon=ft.Icons.SEARCH,
                            on_change=_on_search,
                            border_radius=12,
                            filled=True,
                            bgcolor=p["surface"],
                            border_color=p["border"],
                            focused_border_color=p["primary"],
                            dense=True,
                        ),
                    )
                )
            list_col = _build_list()
            list_col_ref["control"] = list_col
            window_height = page.window.height or 600
            max_height = min(int(window_height * 0.55), 350)
            scrollbar_theme = ft.ScrollbarTheme(
                thumb_visibility=True,
                thumb_color=p["primary"],
                thickness=4,
                radius=8,
                track_visibility=False,
            )
            controls.append(
                ft.Container(
                    content=list_col,
                    padding=ft.Padding.symmetric(horizontal=12, vertical=6),
                    height=max_height,
                    clip_behavior=ft.ClipBehavior.HARD_EDGE,
                    theme=ft.Theme(scrollbar_theme=scrollbar_theme),
                )
            )
            controls.append(
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=14, vertical=8),
                    content=ft.Container(
                        padding=ft.Padding.symmetric(vertical=12, horizontal=12),
                        border_radius=12,
                        border=ft.Border.all(1, p["border"]),
                        ink=True,
                        on_click=lambda _: _switch_to_add_dialog(),
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.CENTER,
                            spacing=6,
                            controls=[
                                ft.Icon(ft.Icons.ADD, size=18, color=p["muted"]),
                                build_text(p, "Add new account"),
                            ],
                        ),
                    ),
                )
            )
            return ft.Column(
                controls=controls,
                spacing=0,
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            )

        window_width = page.window.width or 500
        dialog_width = min(460, int(window_width * 0.9))
        page.show_dialog(
            ft.AlertDialog(
                content=ft.Container(
                    width=dialog_width,
                    padding=ft.Padding.only(bottom=20),
                    content=_build_dialog_content(),
                ),
                bgcolor=p["surface"],
                shape=ft.RoundedRectangleBorder(radius=20),
                modal=True,
            )
        )

    # -------------------------------------------------------------------------
    # EDIT ACCOUNT. Same pattern as delete: close the sheet, show the edit
    # dialog, then reopen the sheet so dialogs are never stacked.
    # -------------------------------------------------------------------------
    def _ask_edit(acc: dict):
        page.pop_dialog()
        _open_edit_dialog(acc)

    def _open_edit_dialog(acc: dict):
        name_field = ft.TextField(label="Name", value=acc["name"], autofocus=True)
        number_field = ft.TextField(label="Account number", value=acc["account_number"])
        def _cancel(_):
            page.pop_dialog()
            _open_saved_accounts_sheet()
        def _save(_):
            new_name = (name_field.value or "").strip()
            new_number = (number_field.value or "").strip()
            name_field.error = None if new_name else "Required"
            number_field.error = None if new_number else "Required"
            if not new_name or not new_number:
                name_field.update()
                number_field.update()
                return
            try:
                if new_name != acc["name"] or new_number != acc["account_number"]:
                    update_account(acc["id"], new_name, new_number)
            except ValueError as ve:
                number_field.error = str(ve)
                number_field.update()
                return
            # keep the "Selected accounts" cards in sync with the change
            for a in selected_accounts:
                if a["account_number"] == acc["account_number"]:
                    a["name"] = new_name
                    a["account_number"] = new_number
            page.pop_dialog()
            refresh_selected_accounts_ui()
            _open_saved_accounts_sheet()

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Edit account"),
                content=ft.Column([name_field, number_field], tight=True),
                actions=[
                    ft.TextButton("Cancel", on_click=_cancel),
                    ft.TextButton("Save", on_click=_save),
                ],
            )
        )

    # -------------------------------------------------------------------------
    # DELETE ACCOUNT (confirmation). The sheet is closed first and reopened
    # afterwards so two dialogs are never stacked.
    # -------------------------------------------------------------------------
    def _ask_delete(acc: dict):
        page.pop_dialog()
        _open_delete_confirm(acc)

    def _open_delete_confirm(acc: dict):
        def _keep(_):
            page.pop_dialog()
            _open_saved_accounts_sheet()
        def _yes(_):
            try:
                delete_account(acc["id"])
            except ValueError as ve:
                page.pop_dialog()
                _snack(str(ve))
                return
            selected_accounts[:] = [
                a for a in selected_accounts
                if a["account_number"] != acc["account_number"]
            ]
            page.pop_dialog()
            refresh_selected_accounts_ui()
            _open_saved_accounts_sheet()
        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                bgcolor=p["surface"],
                shape=ft.RoundedRectangleBorder(radius=20),
                content=ft.Container(
                    width=300,
                    content=ft.Column(
                        tight=True,
                        spacing=12,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Container(
                                width=52,
                                height=52,
                                border_radius=26,
                                bgcolor=p["primary"] + "1A",
                                alignment=ft.Alignment.CENTER,
                                content=ft.Icon(ft.Icons.DELETE_OUTLINE, color=p["primary"], size=26),
                            ),
                            build_text(p, "Delete this account?", is_primary=True, weight=ft.FontWeight.BOLD, size=18),
                            build_text(p, f"{acc['name']} ({acc['account_number']})", is_primary=False, size=14),
                            build_text(p, "Bills you already paid are kept.", is_primary=False, size=12),
                            ft.Button("Yes, delete", bgcolor=p["primary"], color=p["on_primary"], on_click=_yes),
                            ft.OutlinedButton("Keep account", on_click=_keep),
                        ],
                    ),
                ),
            )
        )

    # -------------------------------------------------------------------------
    # ADD ACCOUNT DIALOG (tile: "Add Account")
    # -------------------------------------------------------------------------
    def _open_add_account_dialog():
        name_field = ft.TextField(label="Name", autofocus=True)
        number_field = ft.TextField(label="Account number")  # letters, numbers, symbols
        def _save_new(_):
            name = (name_field.value or "").strip()
            number = (number_field.value or "").strip()
            name_field.error = None if name else "Required"
            number_field.error = None if number else "Required"
            if not name or not number:
                name_field.update()
                number_field.update()
                return
            if profile_id is None:
                number_field.error = "No profile selected"
                number_field.update()
                return
            try:
                add_account(profile_id, bill_type, name, number)
            except ValueError as ve:
                number_field.error = str(ve)
                number_field.update()
                return
            page.pop_dialog()
            _snack("Account saved")
        page.show_dialog(
            ft.AlertDialog(
                title=ft.Text("Add new account"),
                content=ft.Column([name_field, number_field], tight=True),
                actions=[
                    ft.TextButton("Cancel", on_click=lambda _: page.pop_dialog()),
                    ft.TextButton("Save", on_click=_save_new),
                ],
            )
        )

    def _switch_to_add_dialog():
        # Close the saved-accounts sheet, then open the ADD dialog
        # (the old code reopened the saved-accounts sheet here by mistake).
        page.pop_dialog()
        _open_add_account_dialog()

    # -------------------------------------------------------------------------
    # PAGE UI
    # -------------------------------------------------------------------------
    add_account_tile = make_bill_tile(
        p, ft.Icons.PERSON_ADD, "Add Account", on_click=lambda e: _open_add_account_dialog(),
    )

    saved_accounts_tile = make_bill_tile(
        p, ft.Icons.BOOKMARK_OUTLINE, "Saved Account", on_click=lambda e: _open_saved_accounts_sheet(),
    )

    # Both tiles expand to fill half the width each, with a 12px gap between them
    add_account_tile.expand = 1
    saved_accounts_tile.expand = 1

    tiles_row = ft.Row(
        controls=[add_account_tile, saved_accounts_tile],
        alignment=ft.MainAxisAlignment.START,
        spacing=12,
        wrap=False,
    )

    # -------------------------------------------------------------------------
    # UI LAYOUT: app bar, subtitle, tiles, back button – all left-aligned at 16px edge
    # -------------------------------------------------------------------------
    content = ft.Column(
        controls=[
            app_bar(config["title"], page, icon=config["icon"]),
            page_subtitle("Add an account or pick a saved one", page),
            tiles_row,
            ft.Container(height=16),
            back_button(_go_back, page),
            ft.Container(height=16),
            selected_host,
        ],
        spacing=0,
        scroll=ft.ScrollMode.AUTO,
    )

    return ft.View(
        route=route,
        controls=[
            ft.SafeArea(expand=True, content=ft.Container(padding=24, content=content)),
        ],
    )
