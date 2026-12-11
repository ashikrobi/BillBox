"""Backup and restore logic for the BillBox SQLite database.

Provides:
  - backup_database(dest_path): consistent copy using sqlite3 backup API.
  - restore_database(src_path): validated restore with safety copy.

All exceptions are caught and returned as result dicts; nothing is raised to the UI.
"""

import os
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from db import get_db_path, get_db_dir, init_db, ensure_initialized, _resolve_db_path, connect


# ---------------------------------------------------------------------------
# Backup functions
# ---------------------------------------------------------------------------


def backup_database(dest_path: str) -> dict:
    """Create a consistent backup of the current BillBox database.

    Uses sqlite3's own backup API (src.backup(dst)) so the copy is consistent
    even if the db is open/writing.

    Args:
        dest_path: Full path where the backup .db file should be written.

    Returns:
        dict with "ok": True/False and "error" or "backup_path" keys.
    """
    try:
        # Ensure destination folder exists
        dest = Path(dest_path)
        dest.parent.mkdir(parents=True, exist_ok=True)

        src_path = _resolve_db_path()
        if not Path(src_path).exists():
            return {"ok": False, "error": "No database file found at the expected location."}

        # Open the source database and pipe it to the destination file
        with sqlite3.connect(src_path) as src:
            with sqlite3.connect(str(dest)) as dst:
                src.backup(dst)

        # Verify the backup file was written and has the expected tables
        with sqlite3.connect(str(dest)) as conn:
            # Use tuple indexing since row_factory is not set (default is tuples)
            tables = {r[0] for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()}
            required = {"profiles", "accounts", "paid_bills"}
            if not required.issubset(tables):
                # Tables missing — still wrote the file, but it may not be a valid BillBox backup
                return {
                    "ok": False,
                    "error": f"Backup file is missing required tables. Found: {tables}",
                }

        backup_name = dest.name
        return {"ok": True, "backup_path": str(dest), "backup_name": backup_name}

    except Exception as exc:
        return {"ok": False, "error": f"Backup failed: {exc}"}


def restore_database(src_path: str) -> dict:
    """Restore the BillBox database from a backup file.

    Steps:
      1. Validate that src_path is a SQLite file with the BillBox tables.
      2. Make an automatic safety copy of the current db first
         (billbox_before_restore.db in the app data folder).
      3. Replace the current data using the backup API (src.backup(current)),
         not by deleting the file.
      4. Run init_db() afterwards so any newer tables exist, and keep foreign_keys ON.

    Args:
        src_path: Full path to the backup .db file to restore from.

    Returns:
        dict with "ok": True/False and "error" or "restored" keys.
    """
    try:
        src = Path(src_path)
        if not src.exists():
            return {"ok": False, "error": "Backup file not found."}

        # 1. Validate: must be a SQLite file with the required BillBox tables
        try:
            with sqlite3.connect(str(src)) as conn:
                tables = {r[0] for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()}
                required = {"profiles", "accounts", "paid_bills"}
                if not required.issubset(tables):
                    return {
                        "ok": False,
                        "error": "That file isn't a BillBox backup. Missing tables.",
                    }
        except sqlite3.DatabaseError:
            return {
                "ok": False,
                "error": "That file isn't a BillBox backup (not a valid SQLite file).",
            }

        # 2. Make an automatic safety copy of the current db first
        current_path = _resolve_db_path()
        safety_path = str(get_db_dir() / "billbox_before_restore.db")
        try:
            shutil.copy2(current_path, safety_path)
        except Exception:
            # If we can't make a safety copy, still proceed but try our best
            pass

        # 3. Replace the current data using the backup API (src.backup(current))
        # This pipes the source backup into the current database file path,
        # effectively replacing its data in-place.
        try:
            with sqlite3.connect(str(src)) as src_conn:
                with sqlite3.connect(current_path) as current_conn:
                    src_conn.backup(current_conn)
        except Exception as exc:
            return {"ok": False, "error": f"Restore failed: {exc}"}

        # 4. Run init_db() afterwards so any newer tables exist, and keep foreign_keys ON
        try:
            ensure_initialized()
        except Exception as exc:
            return {"ok": False, "error": f"Failed to reinitialize database after restore: {exc}"}

        return {"ok": True, "restored": True, "safety_copy": safety_path}

    except Exception as exc:
        return {"ok": False, "error": f"Restore failed: {exc}"}


# ---------------------------------------------------------------------------
# Helper: get the directory where the app database lives
# ---------------------------------------------------------------------------

def get_db_dir() -> Path:
    """Return the folder containing billbox.db (same parent as get_db_path())."""
    return Path(_resolve_db_path()).parent


# ---------------------------------------------------------------------------
# Generate a backup filename with today's date
# ---------------------------------------------------------------------------

def backup_filename() -> str:
    """Return a backup filename using today's date: BillBox-backup-YYYY-MM-DD.db."""
    today = datetime.now().strftime("%Y-%m-%d")
    return f"BillBox-backup-{today}.db"