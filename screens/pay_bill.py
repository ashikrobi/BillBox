"""Pay Bill screen: grid of bill types."""
import flet as ft

from theme import (
    build_text,
    get_palette,
    is_dark_mode,
    make_bill_tile,
)

from db import get_profile_by_name

from components import app_bar, page_header, page_subtitle, back_button

PROFILE_HOME_ROUTE = "/profile/home"

ROUTE = "/pay-bill"

BILL_ROUTES = {
    "Gas": "/bill/gas",
    "Electricity": "/bill/electricity",
    "Internet": "/bill/internet",
}


def build_content(page) -> ft.Column:
    p = get_palette(is_dark_mode(page))

    def _route(label):
        return lambda _: page.run_task(page.push_route, BILL_ROUTES[label])

    # All four tiles use the same helper for identical size/shape/spacing
    # Use PENDING_OUTLINED if available, else MORE_HORIZ_ROUNDED, else MORE_HORIZ
    more_soon_icon = (
        getattr(ft.Icons, "PENDING_OUTLINED", None)
        or getattr(ft.Icons, "MORE_HORIZ_ROUNDED", None)
        or getattr(ft.Icons, "MORE_HORIZ", None)
        or ft.Icons.HELP_OUTLINE  # fallback
    )
    cards = [
        make_bill_tile(p, ft.Icons.LOCAL_FIRE_DEPARTMENT, "Gas", on_click=_route("Gas")),
        make_bill_tile(p, ft.Icons.BOLT, "Electricity", on_click=_route("Electricity")),
        make_bill_tile(p, ft.Icons.WIFI, "Internet", on_click=_route("Internet")),
        make_bill_tile(p, more_soon_icon, "More soon", enabled=False),
    ]

    return ft.Column(
        controls=[
            page_subtitle("Choose a bill type", page),
            ft.ResponsiveRow(
                controls=[
                    ft.Container(col={"xs": 6, "sm": 4, "md": 3}, content=card)
                    for card in cards
                ],
                spacing=12,
                run_spacing=12,
            ),
            back_button(
                lambda _: page.run_task(page.push_route, PROFILE_HOME_ROUTE),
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
    owner = (profile or {}).get("owner_name", "") or name
    return ft.View(
        route=route,
        controls=[
            app_bar(owner, page),
            ft.SafeArea(expand=True, content=ft.Container(padding=24, content=build_content(page))),
        ],
    )
