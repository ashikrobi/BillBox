"""Profile home screen: welcome + Pay Bill entry point."""
import flet as ft

from db import get_profile_by_name
from theme import (
    build_text,
    get_palette,
    is_dark_mode,
)
from components import app_bar, page_header, dashed_tile, back_button

from .pay_bill import ROUTE as PAY_BILL_ROUTE
from .paid_bills import ROUTE as PAID_BILLS_ROUTE
PROFILES_ROUTE = "/profiles"

ROUTE = "/profile/home"


def build_content(page) -> ft.Column:
    p = get_palette(is_dark_mode(page))
    name = page.state.get("profile", "")
    profile = get_profile_by_name(name) if name else None
    owner = (profile or {}).get("owner_name", "") or name

    def _pay_bill(_):
        page.run_task(page.push_route, PAY_BILL_ROUTE)

    def _paid_bills(_):
        page.run_task(page.push_route, PAID_BILLS_ROUTE)

    tiles_row = ft.Row(
        controls=[
            ft.Container(
                content=dashed_tile(ft.Icons.RECEIPT_LONG_ROUNDED, "Pay Bill", on_click=_pay_bill, palette=p),
                expand=1,
            ),
            ft.Container(
                content=dashed_tile(ft.Icons.HISTORY, "Paid Bills", on_click=_paid_bills, palette=p),
                expand=1,
            ),
        ],
        spacing=12,
    )

    return ft.Column(
        controls=[
            page_header(
                title=f"Welcome, {owner}",
                subtitle="What would you like to do?",
            ),
            tiles_row,
            back_button(
                lambda _: page.run_task(page.push_route, PROFILES_ROUTE),
                page,
            ),
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
    )


def build_view(page: ft.Page, route: str) -> ft.View:
    from components import app_bar
    name = page.state.get("profile", "")
    profile = get_profile_by_name(name) if name else None
    profile_name = profile.get("profile_name", name) if profile else name
    owner = (profile or {}).get("owner_name", "") or name
    return ft.View(
        route=route,
        controls=[
            app_bar(profile_name, page),
            ft.SafeArea(expand=True, content=ft.Container(padding=24, content=build_content(page))),
        ],
    )
