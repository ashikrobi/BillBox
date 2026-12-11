"""Profile home screen: welcome + Pay Bill entry point."""
import flet as ft

from db import get_profile_by_name
from theme import (
    build_text,
    get_colors,
    TextSize,
)
from components import app_bar, page_header, dashed_tile, back_button

from .pay_bill import ROUTE as PAY_BILL_ROUTE
from .paid_bills import ROUTE as PAID_BILLS_ROUTE
PROFILES_ROUTE = "/profiles"

ROUTE = "/profile/home"


def build_content(page) -> ft.Column:
    p = get_colors(page)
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

    # Two-line welcome header using the shared type scale
    welcome_column = ft.Column(
        controls=[
            # Line 1: "Welcome,"
            ft.Text(
                "Welcome,",
                size=TextSize.BODY,
                color=ft.Colors.with_opacity(0.6, ft.Colors.ON_SURFACE),
            ),
            # Line 2: owner's name with ellipsis for long names
            ft.Text(
                owner,
                size=TextSize.TITLE,
                weight=ft.FontWeight.W_700,
                max_lines=2,
                overflow=ft.TextOverflow.ELLIPSIS,
            ),
            # "What would you like to do?" below with 4px spacing
            ft.Text(
                "What would you like to do?",
                size=TextSize.BODY,
                color=ft.Colors.with_opacity(0.6, ft.Colors.ON_SURFACE),
            ),
        ],
        spacing=4,  # 4px gap between lines
    )

    return ft.Column(
        controls=[
            welcome_column,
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
