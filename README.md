# BillBox

BillBox is a bill tracking app built with Flet and Python for Windows and Android.

## Features

- Profiles to separate households or budgets
- Pay Bill for Gas, Electricity, and Internet
- Saved accounts for quick bill entry
- Paid Bills history with daily totals
- Light and dark themes

## Tech

- Flet 1.1.4
- Python 3.12+
- SQLite with foreign keys

## Getting started

Requires uv and Python 3.12 or newer.

```bash
uv sync
uv run python main.py
```

`uv sync` creates the virtual environment and installs dependencies.
`uv run python main.py` starts the app; `flet run main.py` also works.
With no profiles yet, the app opens on the create-profile screen.

## Project structure

- `main.py` — entry point: window setup, routing, theme handling, first-run database init
- `db.py` — owns SQLite: creates tables on first run and stores the database in the user's app-data folder, never in the source folder
- `theme.py` — colour palettes and theme helpers for light and dark modes
- `components.py` — shared design system: app bar, page header, avatar, primary button
- `screens/` — one file per page; `shared_bill.py` holds shared bill-page logic

## Data and privacy

All data is stored locally on the user's device. The repository contains no
user data: the committed `.db` files are empty (schema only).

## Status

Work in progress. The Windows version works; an Android build is planned.

## License

BillBox is licensed under the GNU General Public License v3.0. See the LICENSE file for details.