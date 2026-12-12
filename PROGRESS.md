# PROGRESS

## Project
BillBox - Flet Python bill & expense manager. Run with `flet run main.py` or `python main.py`.

## Current Status
Settings page uses custom AppBar (no logo overlap) for clean header: [Back button] [Settings title]. Backup/Restore uses Flet 1.x FilePicker service pattern (page.services.append, page.run_task, src_bytes for Android/Windows portability). Restore validates JSON and uses single SQLite transaction (BEGIN/COMMIT/ROLLBACK). Theme tile and Appearance section preserved. Export uses get_db_path() (not hardcoded path).

## Done
- [x] Added logo mark to app_bar using theme tokens p["primary"] and p["on_primary"]
- [x] Changed page_subtitle padding to ft.Padding.symmetric(horizontal=24, vertical=12)
- [x] Replaced all 15 hex color values in paid_bills.py with palette references
- [x] Replaced all hardcoded colors in profile_list.py with palette references
- [x] Replaced error color in create_profile.py with palette reference
- [x] Replaced bill type icon colors and ERROR_RED constant in shared_bill.py with palette references
- [x] Added 24px side padding to profile_home.py content container
- [x] Verified no hex color values remain in any screen files (15 files checked)
- [x] Verified all modified files have valid syntax
- [x] settings: use shared themed page wrapper (commit 5bf1f43)
- [x] settings: replace theme dropdown with tile row (commit 5bf1f43)
- [x] profile list: app bar icon spacing (commit 7559a3d)
- [x] settings: fix header overlap - logo removed from AppBar, header is [Back button] [Settings title] (this session)
- [x] settings: fix backup/restore - FilePicker uses Flet 1.x service pattern (page.services.append, page.run_task, src_bytes) (this session)

## In Progress
- None

## Next Steps
- None (all requested tasks complete)

## Decisions
- (2026-12-12) Settings page uses `components.app_bar()` and returns `ft.View` following the same pattern as profile_list.py, home.py, profile_home.py, paid_bills.py
- (2026-12-12) Theme dropdown removed; tapping Theme tile opens an AlertDialog with RadioGroup (System/Light/Dark) wired to page.theme_mode
- (2026-12-12) Cloud icon wrapped in Container with padding=36px right, width=76, height=48 for touch area >= 40x40

## Known Issues / Risks
- No remaining Dropdown.border_color usage found (only TextField.border_color in shared_bill.py which is not deprecated)
- Settings page theme switcher dialog requires page.reload or view rebuild to apply theme changes visually; implemented via page.views.clear() + page.views.append(build_view) + page.update()
