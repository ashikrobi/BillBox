# PROGRESS

## Project
BillBox - Flet Python bill & expense manager. Run with `flet run main.py` or `python main.py`.

## Current Status
Settings page uses custom AppBar (no logo overlap) with a title-only header; the Back button is full width at the bottom of the scrollable content, 24px below the Restore from backup card (Column spacing 12 + margin top 12). Backup/Restore uses Flet 1.x FilePicker service pattern (page.services.append, page.run_task, src_bytes for Android/Windows portability). Restore validates JSON and uses single SQLite transaction (BEGIN/COMMIT/ROLLBACK). Theme setting removed: Settings shows only Data section (Back up data, Restore from backup) + Back; app always follows system light/dark (page.theme_mode = SYSTEM at startup in main.py; no saved theme is read or applied). Export uses get_db_path() (not hardcoded path). _export_for_backup definition restored above its call (it had been swallowed by a comment in b52d31d, causing NameError on Back up data).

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
- [x] settings: move Back button to bottom of scrollable content, full width, 24px below Theme card; header title-only (this session)
- [x] components: add full_width option to back_button reusing the same pill style/colors (this session)
- [x] settings: restore _export_for_backup definition before its call, fixing pre-existing NameError on Back up data (this session)
- [x] settings: remove Theme setting + Appearance section + theme chooser; Settings now Data section (Back up data, Restore from backup) + Back only; app follows system light/dark (commit d54514e)
- [x] Task A: Replace ft.ElevatedButton with ft.Button in screens/settings.py for Flet 1.x compatibility (this session)
- [x] Task B: Add cloud-upload icon button to Create Profile app bar, with correct back navigation (this session)
- [x] Task B: Restore missing restore_tile in settings.py layout (this session)

## In Progress
- None

## Done
- [x] (2026-12-12) Back button on Settings navigates to real home page (/profile/home) instead of placeholder (/)
- [x] (2026-12-12) Settings -> Back lands on the real home page with the Pay Bill grid, in both light and dark themes

- [x] (2026-12-14) Let user choose where billbox.db is stored for Syncthing folder:
  - db.py: resolve db folder in order: BILLBOX_DB_DIR env var, config.json db_folder, default path
  - SQLite PRAGMA: foreign_keys=ON, journal_mode=DELETE, timeout=10 on every connection
  - Settings page: "Database location" card under Data with "Choose folder" and "Use default" buttons
  - Android: MANAGE_EXTERNAL_STORAGE permission check + Flet permission handler integration
  - Config persistence: db_folder saved to config.json with "Restart the app to apply" message

- [x] (2026-12-14) Task A: Replace ft.ElevatedButton → ft.Button in settings.py (crash fix)
- [x] (2026-12-14) Task B: Add Settings cloud icon to Create Profile and profile list app bars
- [x] (2026-12-14) Task B: Restore missing restore_tile tile in settings.py build_content
- [x] (2026-12-14) Task B: Wire restore_tile to restore_flow handler
- [x] (2026-12-14) Task B: After restore/new folder, route correctly (/profiles or /profile/create)
- [x] (2026-12-14) Task B: Settings back button returns to Create Profile if no profiles, otherwise profile list

## Decisions
- (2026-12-12) Settings page uses `components.app_bar()` and returns `ft.View` following the same pattern as profile_list.py, home.py, profile_home.py, paid_bills.py
- (2026-12-12) Theme dropdown removed; tapping Theme tile opens an AlertDialog with RadioGroup (System/Light/Dark) wired to page.theme_mode
- (2026-12-12) Cloud icon wrapped in Container with padding=36px right, width=76, height=48 for touch area >= 40x40
- (2026-12-12) Back button full width uses an optional full_width flag on components.back_button (pill expand=True inside a bare Row) instead of duplicating the pill style
- (2026-12-12) 24px gap is Column spacing 12 + margin top 12; a height=24 spacer plus spacing would total 48px
- (2026-12-12) Moved _export_for_backup above the backup try block; in b52d31d its def line was commented out and the body sat inside the except block, causing NameError
- (2026-12-14) Flet 1.x renamed ft.ElevatedButton to ft.Button; replaced all occurrences project-wide
- (2026-12-14) Added settings_from page state to track referrer for correct Back navigation
- (2026-12-14) After restore or new database folder, app routes to /profiles if profiles exist, else /profile/create

## Known Issues / Risks
- Pre-existing (not touched): theme dialog Apply reads page.theme_mode instead of the RadioGroup selection, so choosing Dark/Light and pressing Apply may not switch the theme visually without reload
- No remaining Dropdown.border_color usage found (only TextField.border_color in shared_bell.py which is not deprecated)
