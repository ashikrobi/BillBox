"""SQLite storage for BillBox profiles and accounts.

This is the ONLY module that touches the database directly.
All other modules must call functions from this module.
"""

import os
import sys
import sqlite3
from pathlib import Path
from contextlib import contextmanager


import json

def app_data_dir() -> Path:
    """Return the folder where the app data should live.

    - When frozen (PyInstaller .exe): APPDATA\\BillBox if APPDATA is set,
      otherwise next to the .exe (sys.executable parent).
    - When running from source: the project folder (same as __file__ parent).
    """
    if getattr(sys, "frozen", False):
        appdata = os.getenv("APPDATA")
        if appdata:
            return Path(appdata) / "BillBox"
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


def _config_path() -> Path:
    """Return the path to config.json in the default app data dir."""
    return app_data_dir() / "config.json"


def _load_config() -> dict | None:
    """Load config.json if it exists, otherwise return None."""
    p = _config_path()
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def _save_config(config: dict) -> None:
    """Save config dict to config.json."""
    p = _config_path()
    p.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")


def resource_path(rel: str) -> Path:
    """Return an absolute path to a resource, works both from source and frozen .exe."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / rel


# ---------------------------------------------------------------------------
# Connection management
# ---------------------------------------------------------------------------

_DB_PATH: str | None = None


def _resolve_db_path() -> str:
    """Resolve the database file path following the configured priority order.

    Priority:
      a) BILLBOX_DB_DIR environment variable
      b) "db_folder" in config.json (stored in the default app data dir)
      c) the current default path (per-platform convention)
    """
    global _DB_PATH
    if _DB_PATH is not None:
        return _DB_PATH

    # a) First check BILLBOX_DB_DIR environment variable
    env_dir = os.getenv("BILLBOX_DB_DIR")
    if env_dir:
        folder = Path(env_dir)
        folder.mkdir(parents=True, exist_ok=True)
        _DB_PATH = str(folder / "billbox.db")
        return _DB_PATH

    # b) Then check config.json for db_folder
    config = _load_config()
    if config and "db_folder" in config:
        folder = Path(config["db_folder"])
        folder.mkdir(parents=True, exist_ok=True)
        # Verify the folder is writable before committing to it
        if _is_writable(folder):
            _DB_PATH = str(folder / "billbox.db")
            return _DB_PATH

    # c) Fall back to the current default path
    if getattr(sys, "frozen", False):
        folder = app_data_dir()
        if not _is_writable(folder):
            appdata = os.getenv("APPDATA")
            if appdata:
                folder = Path(appdata) / "BillBox"
            else:
                folder = Path.cwd()
    else:
        # Android / Flet: use FLET_APP_STORAGE_DATA if set
        base = os.getenv("FLET_APP_STORAGE_DATA")
        if base:
            folder = Path(base)
        else:
            # Windows: use %APPDATA%\\BillBox
            if os.name == "nt":
                appdata = os.getenv("APPDATA")
                if appdata:
                    folder = Path(appdata) / "BillBox"
                else:
                    folder = Path.cwd()
            else:
                # Linux/macOS fallback: ~/.local/share/BillBox
                folder = Path.home() / ".local" / "share" / "BillBox"

    folder.mkdir(parents=True, exist_ok=True)
    _DB_PATH = str(folder / "billbox.db")
    return _DB_PATH


def _is_writable(folder: Path) -> bool:
    """Return True if the given folder is writable.
    Creates a .write_test file, writes to it, then deletes it.
    Returns False if any OSError occurs.
    """
    try:
        folder.mkdir(parents=True, exist_ok=True)
        test = folder / ".write_test"
        test.write_text("x")
        test.unlink()
        return True
    except OSError:
        return False


def get_db_path() -> str:
    """Return the resolved database file path (for display in settings)."""
    return _resolve_db_path()


def get_db_dir() -> Path:
    """Return the folder containing billbox.db (same parent as get_db_path())."""
    from pathlib import Path
    return Path(_resolve_db_path()).parent


def connect() -> sqlite3.Connection:
    """Open a database connection with standard pragmas and row factory returning dicts.

    Short-lived: caller must close the connection when done.
    """
    path = _resolve_db_path()
    conn = sqlite3.connect(path, timeout=10)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = DELETE")
    conn.row_factory = lambda cursor, row: {col[0]: row[i] for i, col in enumerate(cursor.description)}
    return conn


@contextmanager
def transaction():
    """Context manager for a database transaction (commit on success, rollback on error)."""
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Schema initialization
# ---------------------------------------------------------------------------

def init_db() -> None:
    """Create tables and indexes if they don't exist. Safe to call multiple times."""
    with transaction() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                profile_name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                owner_name TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
                bill_type TEXT NOT NULL CHECK(bill_type IN ('gas', 'electricity', 'internet')),
                name TEXT NOT NULL,
                account_number TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(profile_id, bill_type, account_number)
            );

            CREATE INDEX IF NOT EXISTS idx_accounts_profile_bill
                ON accounts(profile_id, bill_type);

            CREATE TABLE IF NOT EXISTS paid_bills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
                bill_type TEXT NOT NULL CHECK(bill_type IN ('gas', 'electricity', 'internet')),
                account_name TEXT NOT NULL,
                account_number TEXT NOT NULL,
                amount REAL NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_paid_bills_profile_date
                ON paid_bills(profile_id, created_at);
        """)


# ---------------------------------------------------------------------------
# Migration from old JSON storage
# ---------------------------------------------------------------------------

def _migrate_from_json_if_needed() -> None:
    """One-time migration from the old JSON storage (storage.py) to SQLite."""
    # Check if migration already happened by looking for any profile
    with connect() as conn:
        cursor = conn.execute("SELECT 1 FROM profiles LIMIT 1")
        if cursor.fetchone():
            return  # Already migrated

    # Load old data
    from storage import load as load_json
    data = load_json()
    profiles = data.get("profiles", [])
    if not profiles:
        return  # Nothing to migrate

    with transaction() as conn:
        for p in profiles:
            profile_name = p.get("profile_name", "").strip()
            owner_name = p.get("owner_name", "").strip()
            if not profile_name or not owner_name:
                continue

            # Insert profile
            cursor = conn.execute(
                "INSERT OR IGNORE INTO profiles (profile_name, owner_name) VALUES (?, ?)",
                (profile_name, owner_name),
            )
            profile_id = cursor.lastrowid
            if profile_id is None:
                # Profile already exists (shouldn't happen on first migration, but be safe)
                row = conn.execute(
                    "SELECT id FROM profiles WHERE profile_name = ? COLLATE NOCASE",
                    (profile_name,),
                ).fetchone()
                if row:
                    profile_id = row["id"]
                else:
                    continue

            # Insert accounts
            accounts = p.get("accounts", {})
            for bill_type in ("gas", "electricity", "internet"):
                for acc in accounts.get(bill_type, []):
                    name = acc.get("name", "").strip()
                    number = acc.get("account_number", "").strip()
                    if name and number:
                        try:
                            conn.execute(
                                "INSERT OR IGNORE INTO accounts (profile_id, bill_type, name, account_number) VALUES (?, ?, ?, ?)",
                                (profile_id, bill_type, name, number),
                            )
                        except sqlite3.IntegrityError:
                            pass  # Duplicate, skip


# ---------------------------------------------------------------------------
# Profile operations
# ---------------------------------------------------------------------------

def create_profile(profile_name: str, owner_name: str) -> int:
    """Create a new profile. Returns the new profile ID.
    Raises ValueError if profile_name is empty or already exists (case-insensitive)."""
    name = (profile_name or "").strip()
    owner = (owner_name or "").strip()
    if not name:
        raise ValueError("Profile name cannot be empty")
    if not owner:
        raise ValueError("Owner name cannot be empty")

    with transaction() as conn:
        try:
            cursor = conn.execute(
                "INSERT INTO profiles (profile_name, owner_name) VALUES (?, ?)",
                (name, owner),
            )
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            raise ValueError(f"A profile named '{name}' already exists")


def list_profiles() -> list[dict]:
    """Return all profiles ordered by creation time (newest first)."""
    with connect() as conn:
        return conn.execute(
            "SELECT id, profile_name, owner_name, created_at FROM profiles ORDER BY created_at DESC"
        ).fetchall()


def get_profile(profile_id: int) -> dict | None:
    """Return a profile by ID, or None if not found."""
    with connect() as conn:
        return conn.execute(
            "SELECT id, profile_name, owner_name, created_at FROM profiles WHERE id = ?",
            (profile_id,),
        ).fetchone()


def get_profile_by_name(profile_name: str) -> dict | None:
    """Return a profile by name (case-insensitive), or None if not found."""
    name = (profile_name or "").strip()
    if not name:
        return None
    with connect() as conn:
        return conn.execute(
            "SELECT id, profile_name, owner_name, created_at FROM profiles WHERE profile_name = ? COLLATE NOCASE",
            (name,),
        ).fetchone()


def update_profile(profile_id: int, profile_name: str, owner_name: str) -> None:
    """Update a profile's name and owner. Raises ValueError on empty/duplicate name."""
    name = (profile_name or "").strip()
    owner = (owner_name or "").strip()
    if not name:
        raise ValueError("Profile name cannot be empty")
    if not owner:
        raise ValueError("Owner name cannot be empty")

    with transaction() as conn:
        # Check if another profile already has this name
        existing = conn.execute(
            "SELECT id FROM profiles WHERE profile_name = ? COLLATE NOCASE AND id != ?",
            (name, profile_id),
        ).fetchone()
        if existing:
            raise ValueError(f"A profile named '{name}' already exists")

        cursor = conn.execute(
            "UPDATE profiles SET profile_name = ?, owner_name = ? WHERE id = ?",
            (name, owner, profile_id),
        )
        if cursor.rowcount == 0:
            raise ValueError(f"Profile with id {profile_id} not found")


def delete_profile(profile_id: int) -> None:
    """Delete a profile. Accounts are deleted automatically via ON DELETE CASCADE."""
    with transaction() as conn:
        cursor = conn.execute("DELETE FROM profiles WHERE id = ?", (profile_id,))
        if cursor.rowcount == 0:
            raise ValueError(f"Profile with id {profile_id} not found")


# ---------------------------------------------------------------------------
# Account operations
# ---------------------------------------------------------------------------

def add_account(profile_id: int, bill_type: str, name: str, account_number: str) -> int:
    """Add an account to a profile. Returns the new account ID.
    Raises ValueError if bill_type is invalid, fields are empty, or duplicate account_number for this profile+bill_type."""
    if bill_type not in ("gas", "electricity", "internet"):
        raise ValueError(f"Invalid bill type: {bill_type}")

    n = (name or "").strip()
    num = (account_number or "").strip()
    if not n:
        raise ValueError("Account name cannot be empty")
    if not num:
        raise ValueError("Account number cannot be empty")

    with transaction() as conn:
        # Verify profile exists
        profile = conn.execute("SELECT id FROM profiles WHERE id = ?", (profile_id,)).fetchone()
        if not profile:
            raise ValueError(f"Profile with id {profile_id} not found")

        try:
            cursor = conn.execute(
                "INSERT INTO accounts (profile_id, bill_type, name, account_number) VALUES (?, ?, ?, ?)",
                (profile_id, bill_type, n, num),
            )
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            raise ValueError("This account is already saved")


def list_accounts(profile_id: int, bill_type: str) -> list[dict]:
    """Return all accounts for a profile and bill type, ordered by creation time."""
    if bill_type not in ("gas", "electricity", "internet"):
        return []

    with connect() as conn:
        return conn.execute(
            "SELECT id, profile_id, bill_type, name, account_number, created_at "
            "FROM accounts WHERE profile_id = ? AND bill_type = ? ORDER BY created_at DESC",
            (profile_id, bill_type),
        ).fetchall()


def delete_account(account_id: int) -> None:
    """Delete an account by ID."""
    with transaction() as conn:
        cursor = conn.execute("DELETE FROM accounts WHERE id = ?", (account_id,))
        if cursor.rowcount == 0:
            raise ValueError(f"Account with id {account_id} not found")


def update_account(account_id: int, name: str, account_number: str) -> None:
    """Change an account's name and number.
    Raises ValueError if a field is empty, the number is already used, or the account is not found."""
    n = (name or "").strip()
    num = (account_number or "").strip()
    if not n:
        raise ValueError("Account name cannot be empty")
    if not num:
        raise ValueError("Account number cannot be empty")

    with transaction() as conn:
        try:
            cursor = conn.execute(
                "UPDATE accounts SET name = ?, account_number = ? WHERE id = ?",
                (n, num, account_id),
            )
        except sqlite3.IntegrityError:
            raise ValueError("This account is already saved")
        if cursor.rowcount == 0:
            raise ValueError(f"Account with id {account_id} not found")


# ---------------------------------------------------------------------------
# Paid bills operations
# ---------------------------------------------------------------------------

def add_paid_bill(
    profile_id: int,
    bill_type: str,
    account_name: str,
    account_number: str,
    amount: float,
    created_at: str | None = None,
) -> int:
    """Record a paid bill for a profile. Returns the new paid_bill ID."""
    if bill_type not in ("gas", "electricity", "internet"):
        raise ValueError(f"Invalid bill type: {bill_type}")

    acc_name = (account_name or "").strip()
    acc_num = (account_number or "").strip()
    if not acc_name:
        raise ValueError("Account name cannot be empty")
    if not acc_num:
        raise ValueError("Account number cannot be empty")
    if amount <= 0:
        raise ValueError("Amount must be greater than zero")

    with transaction() as conn:
        profile = conn.execute("SELECT id FROM profiles WHERE id = ?", (profile_id,)).fetchone()
        if not profile:
            raise ValueError(f"Profile with id {profile_id} not found")

        if created_at:
            cursor = conn.execute(
                "INSERT INTO paid_bills (profile_id, bill_type, account_name, account_number, amount, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (profile_id, bill_type, acc_name, acc_num, amount, created_at),
            )
        else:
            cursor = conn.execute(
                "INSERT INTO paid_bills (profile_id, bill_type, account_name, account_number, amount) "
                "VALUES (?, ?, ?, ?, ?)",
                (profile_id, bill_type, acc_name, acc_num, amount),
            )
        return cursor.lastrowid


def list_paid_bills(profile_id: int) -> list[dict]:
    """Return all paid bills for a profile, ordered by created_at DESC, id DESC."""
    with connect() as conn:
        return conn.execute(
            "SELECT id, profile_id, bill_type, account_name, account_number, amount, created_at "
            "FROM paid_bills WHERE profile_id = ? ORDER BY created_at DESC, id DESC",
            (profile_id,),
        ).fetchall()


def delete_paid_bills_by_date(profile_id: int, date_key_str: str) -> int:
    """Delete all paid bills for a profile matching a date_key string (e.g. '2026-9-23' or '2026-09-23').
    Returns number of deleted rows."""
    with transaction() as conn:
        rows = conn.execute(
            "SELECT id, created_at FROM paid_bills WHERE profile_id = ?",
            (profile_id,),
        ).fetchall()

        ids_to_delete = []
        for r in rows:
            ts = r["created_at"]
            d_part = ts.split()[0]
            try:
                parts = [int(p) for p in d_part.split("-")]
                formatted = f"{parts[0]}-{parts[1]}-{parts[2]}"  # e.g. 2026-9-23
                iso = f"{parts[0]:04d}-{parts[1]:02d}-{parts[2]:02d}"  # e.g. 2026-09-23
                if date_key_str in (formatted, iso, d_part):
                    ids_to_delete.append(r["id"])
            except Exception:
                if date_key_str == d_part:
                    ids_to_delete.append(r["id"])

        if ids_to_delete:
            placeholders = ",".join("?" for _ in ids_to_delete)
            cursor = conn.execute(
                f"DELETE FROM paid_bills WHERE id IN ({placeholders})",
                ids_to_delete,
            )
            return cursor.rowcount
        return 0


# ---------------------------------------------------------------------------
# Settings (theme persistence)
# ---------------------------------------------------------------------------

def get_theme() -> str:
    """Return the saved theme ('dark' or 'light'), defaulting to 'system'."""
    with connect() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        row = conn.execute("SELECT value FROM settings WHERE key = 'theme'").fetchone()
        return row["value"] if row else "system"


def set_theme(theme: str) -> None:
    """Save the theme setting ('dark', 'light', or 'system')."""
    if theme not in ("dark", "light", "system"):
        raise ValueError(f"Invalid theme: {theme}")
    with transaction() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        conn.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES ('theme', ?)",
            (theme,),
        )

# ---------------------------------------------------------------------------
# Convenience: initialize on import (for backward compatibility with existing code that calls init_db())
# ---------------------------------------------------------------------------

# Don't auto-initialize on import; let main.py call init_db() explicitly after wiring.
# But we do expose a function that callers can use to ensure DB is ready.
def ensure_initialized() -> None:
    """Initialize DB and run one-time migration if needed."""
    init_db()
    _migrate_from_json_if_needed()

