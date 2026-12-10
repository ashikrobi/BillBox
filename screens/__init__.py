"""Screen builders.

Each module exposes:
    ROUTE   - the URL path this screen maps to.
    build_view(page, route) -> ft.View  - builds the whole screen (app bar + content).

Screens resolve colors via ``theme`` helpers and read/write data via ``storage``.
"""

from .accounts import ROUTE as ACCOUNTS_ROUTE
from .accounts import build_view as accounts_build_view
from .create_profile import ROUTE as CREATE_PROFILE_ROUTE
from .create_profile import build_view as create_profile_build_view
from .home import ROUTE as HOME_ROUTE
from .home import build_view as home_build_view
from .profile_list import ROUTE as PROFILES_ROUTE
from .profile_list import build_view as profiles_build_view
from .settings import ROUTE as SETTINGS_ROUTE
from .settings import build_view as settings_build_view

ROUTES = [HOME_ROUTE, PROFILES_ROUTE, CREATE_PROFILE_ROUTE, ACCOUNTS_ROUTE, SETTINGS_ROUTE]

__all__ = [
    "ACCOUNTS_ROUTE",
    "HOME_ROUTE",
    "PROFILES_ROUTE",
    "ROUTES",
    "SETTINGS_ROUTE",
    "accounts_build_view",
    "home_build_view",
    "profiles_build_view",
    "settings_build_view",
]
