"""Paid Bills screen: history of paid bills grouped by date."""
import flet as ft
from datetime import datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from flet import Control

from db import delete_paid_bills_by_date, list_paid_bills, get_profile_by_name
from theme import (
    build_text,
    get_palette,
    is_dark_mode,
)

PROFILE_HOME_ROUTE = "/profile/home"

ROUTE = "/paid-bills"


def _bill_type_icon(bill_type: str, palette: dict) -> ft.Icon:
    """Return the icon for a bill type."""
    icons = {
        "gas": ft.Icons.LOCAL_FIRE_DEPARTMENT,
        "electricity": ft.Icons.BOLT,
        "internet": ft.Icons.WIFI,
    }
    return ft.Icon(icons.get(bill_type, ft.Icons.HELP_OUTLINE), size=20, color=palette["primary"])


def _format_amount(amount: float) -> str:
    """Format amount with thousands separators, no trailing .00."""
    if amount == int(amount):
        return f"{int(amount):,}"
    return f"{amount:,.2f}"


def _date_key_from_ts(ts: str) -> str:
    """Extract date key like '2026-9-23' from timestamp string."""
    d_part = ts.split()[0]
    try:
        parts = [int(p) for p in d_part.split("-")]
        return f"{parts[0]}-{parts[1]}-{parts[2]}"
    except Exception:
        return d_part


def _month_header_from_ts(ts: str) -> str:
    """Extract uppercase month header like 'OCTOBER 2026' from timestamp string."""
    d_part = ts.split()[0]
    try:
        parts = [int(p) for p in d_part.split("-")]
        month_names = [
            "JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE",
            "JULY", "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER"
        ]
        return f"{month_names[parts[1] - 1]} {parts[0]}"
    except Exception:
        return d_part


def _parse_ts_for_sort(ts: str) -> tuple:
    """Parse timestamp for sorting (year, month, day, hour, minute, second)."""
    try:
        dt = datetime.fromisoformat(ts.replace(" ", "T"))
        return (dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second)
    except Exception:
        return (0, 0, 0, 0, 0, 0)


def build_content(page, refresh=None) -> ft.Column:
    p = get_palette(is_dark_mode(page))
    state = page.state
    profile_name = state.get("profile", "")
    profile = get_profile_by_name(profile_name) if profile_name else None
    profile_id = profile["id"] if profile else None

    bills = list_paid_bills(profile_id) if profile_id else []

    if not bills:
        return ft.Column(
            controls=[
                ft.Container(height=60),
                ft.Icon(ft.Icons.RECEIPT_LONG, size=44, color=p["muted"]),
                ft.Container(height=12),
                build_text(p, "Nothing here!", is_primary=True, weight=ft.FontWeight.W_500, size=18),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=0,
            scroll=ft.ScrollMode.AUTO,
        )

    # Group by date key
    groups: dict[str, list[dict]] = {}
    for bill in bills:
        date_key = _date_key_from_ts(bill["created_at"])
        groups.setdefault(date_key, []).append(bill)

    # Sort date keys by real date value (newest first)
    def sort_key(dk: str):
        try:
            parts = [int(p) for p in dk.split("-")]
            return (-parts[0], -parts[1], -parts[2])
        except Exception:
            return (0, 0, 0)

    sorted_date_keys = sorted(groups.keys(), key=sort_key)

    # Build month headers and date rows
    rows = []
    last_month_header = None
    for date_key in sorted_date_keys:
        month_header = _month_header_from_ts(groups[date_key][0]["created_at"])
        if month_header != last_month_header:
            rows.append(
                ft.Container(
                    content=build_text(p, month_header, is_primary=False, weight=ft.FontWeight.W_600, size=13),
                    padding=ft.Padding.only(top=16, bottom=4, left=4),
                )
            )
            last_month_header = month_header

        day_bills = groups[date_key]
        bill_count = len(day_bills)

        def _open_total_popup(e, dk=date_key, bills_list=day_bills):
            _show_total_popup(page, p, dk, bills_list)

        def _delete_date(e, dk=date_key):
            if profile_id is not None:
                _confirm_delete_date(page, p, profile_id, dk, refresh)

        # Row content: date on left, trash on right
        date_text = build_text(p, date_key, is_primary=True, weight=ft.FontWeight.W_500, size=16)
        count_text = build_text(p, f"{bill_count} bill{'s' if bill_count != 1 else ''}", is_primary=False, size=12)

        left_col = ft.Column(
            controls=[date_text, count_text],
            spacing=2,
            expand=True,
        )

        trash_btn = ft.IconButton(
                    icon=ft.Icons.DELETE_OUTLINE,
                    icon_color=p["muted"],
                    icon_size=18,
                    tooltip="Delete all bills for this date",
                    on_click=_delete_date,
                    style=ft.ButtonStyle(
                        bgcolor={ft.ControlState.HOVERED: p["surface"]},
                        shape=ft.RoundedRectangleBorder(radius=8),
                    ),
                )

        row_content = ft.Row(
            controls=[left_col, trash_btn],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        # Use make_tile_container for the bordered row with hover effect
        from theme import make_tile_container

        row_tile = make_tile_container(
            p,
            row_content,
            on_click=_open_total_popup,
            enabled=True,
        )
        row_tile.padding = ft.Padding.symmetric(vertical=14, horizontal=16)
        row_tile.border = ft.Border.all(1, p["border"])

        rows.append(row_tile)

    # Scrollable list with visible scrollbar
    scrollbar_theme = ft.ScrollbarTheme(
        thumb_visibility=True,
        thumb_color=p["primary"],
        thickness=5,
        radius=8,
        track_visibility=False,
    )

    list_column: ft.Column = ft.Column(
        controls=rows,  # type: ignore[list-item]
        spacing=8,
        scroll=ft.ScrollMode.AUTO,
    )

    list_container = ft.Container(
        content=list_column,
        theme=ft.Theme(scrollbar_theme=scrollbar_theme),
        expand=True,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
    )

    return ft.Column(
        controls=[list_container],
        spacing=0,
        expand=True,
        scroll=ft.ScrollMode.HIDDEN,
    )


def _show_total_popup(page: ft.Page, palette: dict, date_key: str, bills_list: list[dict]):
    """Show AlertDialog with bill details and total for the date."""
    # Build bill rows
    bill_rows = []
    total = 0.0
    for bill in bills_list:
        total += bill["amount"]
        icon = _bill_type_icon(bill["bill_type"], palette)
        name_text = build_text(palette, bill["account_name"], is_primary=True, weight=ft.FontWeight.W_500, size=16)
        amount_text = build_text(palette, _format_amount(bill["amount"]), is_primary=True, weight=ft.FontWeight.BOLD, size=16)
        account_text = build_text(palette, bill["account_number"], is_primary=False, size=12)

        bill_rows.append(
            ft.Container(
                padding=ft.Padding.symmetric(vertical=10, horizontal=16),
                content=ft.Row(
                    controls=[
                        ft.Row(
                            controls=[icon, name_text],
                            spacing=10,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        ft.Column(
                            controls=[amount_text, account_text],
                            spacing=2,
                            horizontal_alignment=ft.CrossAxisAlignment.END,
                            expand=True,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
            )
        )

    # Total row
    total_text = build_text(palette, "Total", is_primary=True, weight=ft.FontWeight.BOLD, size=16)
    total_amount_text = build_text(palette, _format_amount(total), is_primary=True, weight=ft.FontWeight.BOLD, size=16)

    total_row = ft.Container(
        padding=ft.Padding.symmetric(vertical=12, horizontal=16),
        content=ft.Row(
            controls=[total_text, total_amount_text],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        ),
        border=ft.Border(top=ft.BorderSide(1, palette["border"])),
    )

    # Scrollable list for bills
    bill_column: ft.Column = ft.Column(
        controls=bill_rows,  # type: ignore[list-item]
        spacing=0,
        scroll=ft.ScrollMode.AUTO,
        tight=True,
    )

    popup_scrollbar_theme = ft.ScrollbarTheme(
        thumb_visibility=True,
        thumb_color=palette["primary"],
        thickness=5,
        radius=8,
        track_visibility=False,
    )

    # Calculate max height for scrollable area (leave room for total row and buttons)
    window_height = page.window.height or 700
    max_height = min(int(window_height * 0.6), 400)

    list_container = ft.Container(
        content=bill_column,
        theme=ft.Theme(scrollbar_theme=popup_scrollbar_theme),
        height=max_height,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
    )

    def _close_popup(_):
        page.pop_dialog()

    dialog = ft.AlertDialog(
        modal=True,
        title=ft.Row(
            controls=[
                build_text(palette, date_key, is_primary=True, weight=ft.FontWeight.BOLD, size=20),
                ft.IconButton(
                    icon=ft.Icons.CLOSE,
                    icon_color=palette["muted"],
                    tooltip="Close",
                    on_click=_close_popup,
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        ),
        content=ft.Container(
            width=min(480, int((page.window.width or 500) * 0.9)),
            content=ft.Column(
                controls=[list_container, total_row],
                spacing=0,
                tight=True,
            ),
        ),
        actions=[
            ft.Container(
                content=ft.Row(
                    controls=[
                        ft.Button(
                            "Close",
                            style=ft.ButtonStyle(
                                bgcolor=palette["primary"],
                                color=palette["surface"],
                                shape=ft.RoundedRectangleBorder(radius=8),
                            ),
                            on_click=_close_popup,
                            expand=True,
                            height=44,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.END,
                ),
                padding=ft.Padding.symmetric(horizontal=16, vertical=8),
            ),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
        actions_padding=ft.Padding.all(0),
        bgcolor=palette["surface"],
        shape=ft.RoundedRectangleBorder(radius=16),
    )

    page.show_dialog(dialog)


def _confirm_delete_date(page: ft.Page, palette: dict, profile_id: int, date_key: str, refresh=None):
    """Show confirmation dialog to delete all bills for a date."""
    icon_badge = ft.Container(
        width=40,
        height=40,
        border_radius=20,
        bgcolor=palette["surface"],
        alignment=ft.Alignment(0, 0),
        content=ft.Icon(ft.Icons.DELETE_OUTLINE, color=palette["primary"], size=20),
    )

    warning_box = ft.Container(
        padding=16,
        border_radius=8,
        bgcolor=palette["surface"],
        border=ft.Border.all(1, palette["primary"]),
        content=ft.Text(
            f"All bills paid on {date_key} will be deleted.",
            color=palette["text"],
            size=14,
        ),
    )

    def _confirm(_):
        deleted = delete_paid_bills_by_date(profile_id, date_key)
        # 1) close the confirmation card first
        page.pop_dialog()
        # 2) refresh only the list inside the page (the View itself is not replaced,
        #    so the dialog layer stays intact and later dialogs still close)
        if refresh is not None:
            refresh()
        else:
            _rebuild_paid_bills_list(page)
        # 3) then the snackbar
        if deleted > 0:
            page.show_dialog(ft.SnackBar(content=ft.Text("Bills deleted"), duration=2000))

    def _cancel(_):
        page.pop_dialog()

    yes_btn = ft.Button(
        "Yes, delete",
        style=ft.ButtonStyle(
            bgcolor=palette["primary"],
            color=palette["on_primary"],
            shape=ft.RoundedRectangleBorder(radius=8),
        ),
        on_click=_confirm,
        height=44,
    )

    keep_btn = ft.OutlinedButton(
        "Keep bills",
        style=ft.ButtonStyle(
            color=palette["text"],
            side=ft.BorderSide(1, palette["border"]),
            shape=ft.RoundedRectangleBorder(radius=8),
        ),
        on_click=_cancel,
        height=44,
    )

    dialog = ft.AlertDialog(
        modal=True,
        content=ft.Container(
            width=320,
            content=ft.Column(
                controls=[
                    ft.Container(
                        content=icon_badge,
                        alignment=ft.Alignment(0, 0),
                        padding=ft.Padding.only(top=8, bottom=8),
                    ),
                    ft.Text(
                        "Delete these bills?",
                        text_align=ft.TextAlign.CENTER,
                        size=20,
                        weight=ft.FontWeight.W_600,
                        color=palette["text"],
                    ),
                    ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Text(
                                    date_key,
                                    size=16,
                                    color=palette["text"],
                                    text_align=ft.TextAlign.CENTER,
                                ),
                                ft.Container(height=8),
                                warning_box,
                                ft.Container(height=14),
                                ft.Column(
                                    controls=[yes_btn, keep_btn],
                                    spacing=8,
                                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                                ),
                            ],
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        padding=ft.Padding.only(top=12, bottom=4),
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                tight=True,
            ),
        ),
        actions=[],
        shape=ft.RoundedRectangleBorder(radius=16),
        bgcolor=palette["surface"],
    )

    page.show_dialog(dialog)


def _rebuild_paid_bills_list(page: ft.Page):
    """Rebuild the paid bills page content in place."""
    page.views.clear()
    page.views.append(build_view(page, page.route))
    page.update()


def build_view(page: ft.Page, route: str) -> ft.View:
    p = get_palette(is_dark_mode(page))

    def _go_back(_):
        page.run_task(page.push_route, PROFILE_HOME_ROUTE)

    host = ft.Container(expand=True)

    def refresh():
        host.content = build_content(page, refresh)
        try:
            host.update()
        except RuntimeError:
            pass  # not mounted yet

    host.content = build_content(page, refresh)

    from components import app_bar
    name = page.state.get("profile", "")
    profile = get_profile_by_name(name) if name else None
    owner = (profile or {}).get("owner_name", "") or name
    return ft.View(
        route=route,
        controls=[
            app_bar(owner, page,
                leading=ft.IconButton(
                    icon=ft.Icons.ARROW_BACK,
                    on_click=_go_back,
                ),
            ),
            ft.SafeArea(expand=True, content=ft.Container(padding=24, content=host)),
        ],
    )