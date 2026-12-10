# BillBox: Project Guide for the AI Assistant

## Project
BillBox is a bill-tracking app built with Flet 1.1.4 (Python).
Targets: Windows (portable .exe) and Android.
Features: profiles, Pay Bill (Gas, Electricity, Internet), saved accounts,
Paid Bills history, light/dark themes. Storage: SQLite with foreign keys.

## Working rules
- Work in small steps: one page or one concern per task.
- Never rewrite whole files to change a few lines. Edit only what is needed.
- Before changing a file, state which files you will touch. Touch nothing else.
- If something unexpected happens, STOP and report. Do not improvise fixes.
- After each working change, commit with a clear message.
- Tag stable points (working-v1, working-v2, ...) so we can roll back.

## Privacy rules
- Never read, print or summarize rows of any .db file. Structure only.
- Never commit real user data, logs, .env files, keys or build output.
- Committed .db files must be empty (schema only).
- Never put real names, emails or absolute user paths (C:\Users\...) in
  code, docs or commit metadata. Git identity: BillBox Dev <dev@example.com>.
- Before every push: git grep --cached -n -a -i for personal names/paths
  must return nothing.

## Code structure
- theme.py and components.py hold the design system (app_bar, page_header,
  avatar, primary_button). Reuse them; do not duplicate styles in screens.
- screens/ holds one file per page. shared_bill.py is shared bill-page logic.
- db.py owns the database: creates tables on first run, and stores the
  database in the user's app-data folder, never in the source folder.

## Flet 1.1.4 pitfalls
- Row does not accept padding: wrap it in a Container.
- Use page.show_dialog(...) / page.pop_dialog(); old APIs such as
  page.show_snack_bar() no longer exist.
- ft.View(...) takes controls as a keyword argument; do not pass it twice.
- Dialogs: close them explicitly after Save/Cancel and test both buttons.

## Design rules
- Pay Bill tile style (dashed border, hover turns solid and tinted) is the
  standard clickable tile across the app.
- Every page uses the shared app bar, header and primary button.

## Status and next steps
- App works overall; UI polish pass in progress, applied page by page.
- Next: Android build (database path and first-run setup first).