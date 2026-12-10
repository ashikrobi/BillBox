"""BillBox — bill & expense manager. Entry point.

Run with:
    python main.py     (Flet manages the event loop)
    flet run main.py   (or `flet run` from the project directory)
"""

import flet as ft

MIN_WINDOW_WIDTH = 360
MIN_WINDOW_HEIGHT = 640

from db import ensure_initialized, set_theme
from screens.create_profile import ROUTE as CREATE_PROFILE_ROUTE
from screens.create_profile import build_view as build_create_profile
from screens.home import build_view as build_home
from screens.paid_bills import ROUTE as PAID_BILLS_ROUTE
from screens.paid_bills import build_view as build_paid_bills
from screens.profile_home import ROUTE as PROFILE_HOME_ROUTE
from screens.profile_home import build_view as build_profile_home
from screens.profile_list import ROUTE as PROFILES_ROUTE
from screens.profile_list import build_view as build_profiles
from screens.pay_bill import ROUTE as PAY_BILL_ROUTE
from screens.pay_bill import build_view as build_pay_bill
from screens.settings import build_view as build_settings

from screens.accounts import build_view as build_accounts
from screens.gas_bill import build_view as build_gas_bill
from screens.electricity_bill import build_view as build_electricity_bill
from screens.internet_bill import build_view as build_internet_bill

GAS_BILL_ROUTE = "/bill/gas"
ELECTRICITY_BILL_ROUTE = "/bill/electricity"
INTERNET_BILL_ROUTE = "/bill/internet"
ROUTES = {
    "/": build_home,
    PROFILES_ROUTE: build_profiles,
    CREATE_PROFILE_ROUTE: build_create_profile,
    PROFILE_HOME_ROUTE: build_profile_home,
    PAY_BILL_ROUTE: build_pay_bill,
    PAID_BILLS_ROUTE: build_paid_bills,
    "/accounts": build_accounts,
    "/settings": build_settings,
    GAS_BILL_ROUTE: build_gas_bill,
    ELECTRICITY_BILL_ROUTE: build_electricity_bill,
    INTERNET_BILL_ROUTE: build_internet_bill,
}


def on_theme_change(e):
    """Apply the chosen theme mode and persist it."""
    page = e.page
    page.theme_mode = "dark" if e.control.value else "light"
    set_theme(page.theme_mode)
    # Apply scrollbar theme to both themes
    _apply_scrollbar_theme(page)
    page.update()


def _apply_scrollbar_theme(page: ft.Page):
    """Apply scrollbar theme to both light and dark themes."""
    scrollbar_theme = ft.ScrollbarTheme(
        thumb_visibility=True,
        thumb_color="#E24B4A",
        thickness=5,
        radius=8,
        track_visibility=False,
    )
    if page.theme is None:
        page.theme = ft.Theme()
    page.theme.scrollbar_theme = scrollbar_theme
    if page.dark_theme is None:
        page.dark_theme = ft.Theme()
    page.dark_theme.scrollbar_theme = scrollbar_theme


def main(page: ft.Page):
    page.title = "BillBox"
    page.theme_mode = ft.ThemeMode.SYSTEM  # default: follow the system
    page.window.min_width = MIN_WINDOW_WIDTH
    page.window.min_height = MIN_WINDOW_HEIGHT
    page.window.width = 420
    page.window.height = 760
    page.state = {}  # Initialize shared state for screens

    # Set default scrollbar theme for the whole app (both light and dark)
    _apply_scrollbar_theme(page)

    # Initialize database (create tables, migrate old data if any)
    ensure_initialized()

    # Wire the shared theme handler (also used by the app bar + settings switch).
    page.on_theme_change = on_theme_change
    page.appbar = ft.AppBar(
        title=ft.Text("BillBox", weight=ft.FontWeight.BOLD, size=22),
        actions=[
            ft.Switch(
                label="Dark Theme",
                thumb_icon=ft.Icons.DARK_MODE,
                on_change=on_theme_change,
            ),
        ],
    )

    def _go_default(e):
        """Handle the first tap to land on the home screen."""
        page.navigate("/", data=e.data if e.data else None)

    page.on_click = _go_default

    def _route_change():
        page.views.clear()
        page.views.append(ROUTES[page.route](page, page.route))
        page.update()

    page.on_route_change = _route_change

    # Decide initial route based on whether profiles exist
    from db import list_profiles
    page.route = CREATE_PROFILE_ROUTE if not list_profiles() else PROFILES_ROUTE
    _route_change()


if __name__ == "__main__":
    ft.run(main=main)
