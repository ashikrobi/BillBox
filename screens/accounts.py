"""Accounts screen: view and add utility accounts for a chosen profile."""

import flet as ft

from db import list_accounts as get_accounts, list_profiles, add_account, get_profile_by_name
from theme import (
    build_accent_button,
    build_card,
    build_text,
    get_palette,
    is_dark_mode,
)

ROUTE = "/accounts"

BILL_TYPES = ["gas", "electricity", "internet"]
BILL_LABELS = {
    "gas": "Gas & Water",
    "electricity": "Electricity",
    "internet": "Internet",
}


def build_content(page) -> ft.Column:
    p = get_palette(is_dark_mode(page))
    state = page.state

    profiles = [pr["profile_name"] for pr in list_profiles()]

    def _set_profile(e):
        profile_name = e.control.value
        state["profile"] = profile_name
        profile = get_profile_by_name(profile_name) if profile_name else None
        profile_id = profile["id"] if profile else None
        state["accounts"] = get_accounts(profile_id, state["bill"]) if profile_id else []
        page.update()

    def _set_bill(e):
        state["bill"] = e.control.value
        profile_name = state.get("profile")
        profile = get_profile_by_name(profile_name) if profile_name else None
        profile_id = profile["id"] if profile else None
        state["accounts"] = get_accounts(profile_id, state["bill"]) if profile_id else []
        page.update()

    cards = [
        build_card(
            p,
            title=acc["name"],
            content=ft.Text(
                acc["account_number"] or "No number set",
                is_primary=False,
            ),
        )
        for acc in state.get("accounts", [])
    ]

    return ft.Column(
        controls=[
            ft.Row(
                controls=[
                    ft.Text("Accounts", weight=ft.FontWeight.BOLD, size=22),
                    ft.Text(f"({len(state.get('accounts', []))})", size=16),
                ],
                spacing=8,
            ),
            ft.Divider(thickness=2),
            ft.Row(
                controls=[
                    ft.Text("Profile", weight=ft.FontWeight.BOLD),
                    ft.Dropdown(
                        options=[ft.dropdown.Option(p) for p in profiles],
                        label="Select a profile",
                        expand=True,
                        on_change=_set_profile,
                    ),
                ],
                spacing=8,
            ),
            ft.Row(
                controls=[
                    ft.Text("Bill type", weight=ft.FontWeight.BOLD),
                    ft.Dropdown(
                        options=[
                            ft.dropdown.Option(t, BILL_LABELS[t]) for t in BILL_TYPES
                        ],
                        label="Select a bill type",
                        expand=True,
                        on_change=_set_bill,
                    ),
                ],
                spacing=8,
            ),
            ft.Divider(thickness=2),
            ft.Column(controls=cards, spacing=12, expand=True),
            ft.Divider(thickness=2),
            build_card(
                p,
                title="Add account",
                content=ft.Column(
                    controls=[
                        ft.TextField(label="Account name", on_change=lambda e: setattr(state, "new_name", e.control.value or "")),
                        ft.TextField(
                            label="Account number",
                            on_change=lambda e: setattr(state, "new_number", e.control.value or ""),
                            keyboard_type=ft.KeyboardType.TEXT,
                        ),
                        build_accent_button(
                            "Add",
                            palette=p,
                            on_click=lambda _: _add_account(page),
                        ),
                    ],
                    spacing=12,
                ),
            ),
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
    )


def _add_account(page) -> None:
    state = page.state
    name = (state.get("new_name", "") or "").strip()
    number = (state.get("new_number", "") or "").strip()
    if not name:
        page.show_dialog(ft.AlertDialog(
            title=ft.Text("Error"),
            content=ft.Text("Name is required"),
            actions=[ft.TextButton("OK", on_click=lambda e: page.pop_dialog())],
        ))
        return
    if not number:
        page.show_dialog(ft.AlertDialog(
            title=ft.Text("Error"),
            content=ft.Text("Account number is required"),
            actions=[ft.TextButton("OK", on_click=lambda e: page.pop_dialog())],
        ))
        return
    try:
        profile_name = state["profile"]
        profile = get_profile_by_name(profile_name) if profile_name else None
        profile_id = profile["id"] if profile else None
        if not profile_id:
            raise ValueError("No profile selected")
        add_account(profile_id, state["bill"], name, number)
    except (KeyError, ValueError) as err:
        page.show_dialog(ft.AlertDialog(
            title=ft.Text("Error"),
            content=ft.Text(str(err)),
            actions=[ft.TextButton("OK", on_click=lambda e: page.pop_dialog())],
        ))
    state["new_name"] = ""
    state["new_number"] = ""
    # Refresh the accounts list
    profile = get_profile_by_name(state["profile"]) if state.get("profile") else None
    profile_id = profile["id"] if profile else None
    state["accounts"] = get_accounts(profile_id, state["bill"]) if profile_id else []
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
