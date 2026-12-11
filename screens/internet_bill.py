"""Internet Bill page - delegates to shared bill page builder."""

from screens.shared_bill import build_bill_page

ROUTE = "/bill/internet"


def build_view(page, route):
    from components import app_bar
    return build_bill_page(page, route, "internet")
