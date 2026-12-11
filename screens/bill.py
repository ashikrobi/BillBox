"""Reusable bill page for gas / electricity / internet accounts."""
import flet as ft

from storage import add_account, get_accounts
from db import get_profile_by_name
from theme import (
    build_accent_button,
    build_text,
    get_palette,
    is_dark_mode,
)


def make_bill_page(bill_type: str):
    """Shared bill page for Gas, Electricity, and Internet."""
    BILL_LABELS = {"gas": "Gas", "electricity": "Electricity", "internet": "Internet"}
    BILL_ICONS = {
        "gas": ft.Icons.LOCAL_FIRE_DEPARTMENT,
        "electricity": ft.Icons.BOLT,
        "internet": ft.Icons.WIFI,
    }
    label = BILL_LABELS.get(bill_type, bill_type.title())

    def build_content(page) -> ft.Column:
        p = get_palette(is_dark_mode(page))
        state = page.state
        state.setdefault("bill_name", "")
        state.setdefault("bill_number", "")

        name_field = ft.TextField(label="Name", value=state["bill_name"])
        number_field = ft.TextField(label="Account number", value=state["bill_number"])

        def _on_name(e):
            state["bill_name"] = e.control.value or ""

        def _on_number(e):
            state["bill_number"] = e.control.value or ""

        name_field.on_change = _on_name
        number_field.on_change = _on_number

        def _show_dialog(title, msg):
            dlg = ft.AlertDialog(
                title=ft.Text(title),
                content=ft.Text(msg),
                actions=[ft.TextButton("OK", on_click=lambda e: _close_dlg(page, dlg))],
            )
            page.show_dialog(dlg)

        def _on_accounts_open(e):
            profile = state.get("profile", "")
            accounts = get_accounts(profile, bill_type) if profile else []
            if accounts:
                e.control.items = [
                    ft.PopupMenuItem(content=f"{a['name']} - {a['account_number']}", on_click=lambda ev, a=a: _fill(a))
                    for a in accounts
                ]
            else:
                e.control.items = []
                e.control.update()
                _show_dialog("Accounts", "Create an account first")

        def _fill(acc):
            state["bill_name"] = acc["name"]
            state["bill_number"] = acc["account_number"]
            name_field.value = acc["name"]
            number_field.value = acc["account_number"]
            page.update()

        def _save(_):
            name = (state.get("bill_name") or "").strip()
            number = (state.get("bill_number") or "").strip()
            if not name or not number:
                _show_dialog("Save", "Both fields are required")
                return
            profile = state.get("profile", "")
            add_account(profile, bill_type, name, number)
            _show_dialog("Saved", "Account saved")
            state["bill_name"] = ""
            state["bill_number"] = ""
            name_field.value = ""
            number_field.value = ""
            page.update()

        def _reset(_):
            state["bill_name"] = ""
            state["bill_number"] = ""
            name_field.value = ""
            number_field.value = ""
            page.update()

        accounts_btn = ft.PopupMenuButton(
            content=ft.Text("Accounts"),
            on_open=_on_accounts_open,
        )

        return ft.Column(
            controls=[
                build_text(p, f"{label} bill", is_primary=True, weight=ft.FontWeight.BOLD, size=22),
                accounts_btn,
                name_field,
                number_field,
                ft.Row(
                    controls=[
                        build_accent_button("Save", palette=p, on_click=_save),
                        ft.Button("Reset", on_click=_reset),
                    ],
                    spacing=12,
                ),
            ],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
        )

    def build_view(page: ft.Page, route: str) -> ft.View:
        from components import app_bar
        back_btn = ft.IconButton(
            icon=ft.Icons.ARROW_BACK,
            on_click=lambda e: page.run_task(page.push_route, "/profile/home"),
        )
        name = page.state.get("profile", "")
        profile = get_profile_by_name(name) if name else None
        owner = (profile or {}).get("owner_name", "") or name
        return ft.View(
            route=route,
            controls=[
                app_bar(
                    f"{label.title()} bill",
                    page,
                    leading=back_btn,
                    icon=BILL_ICONS.get(bill_type),
                ),
                ft.SafeArea(expand=True, content=ft.Container(padding=24, content=build_content(page))),
            ],
        )

    return build_view


def _close_dlg(page, dlg):
    page.pop_dialog()
