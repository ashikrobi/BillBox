"""Persistent storage backed by SQLite (db.py).

This module is kept for backward compatibility and one-time migration from
the old JSON format. All write operations now use db.py directly; the
functions below delegate to db.py so that callers (e.g. screens) continue
to work without import changes.

Data lives in the SQLite database created and managed by db.py.
"""

import os
from pathlib import Path


DATA_FILENAME = "data.json"


def data_path() -> str:
    """Full path to the old JSON data file (for migration lookup only)."""
    base = os.getenv("FLET_APP_STORAGE_DATA")
    folder = Path(base) if base else Path.home() / ".billbox_data"
    folder.mkdir(parents=True, exist_ok=True)
    return str(folder / DATA_FILENAME)


# ---------------------------------------------------------------------------
# Load (used by one-time migration only)
# ---------------------------------------------------------------------------


def load() -> dict:
    """Read the old JSON data file.

    Returns ``{"profiles": []}`` on any missing/invalid file.
    This function is intentionally kept so that ``_migrate_from_json_if_needed()``
    can read the legacy format.  It no longer writes anything.
    """
    try:
        with open(data_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict) and "profiles" in data:
                return data
    except Exception:
        pass
    return {"profiles": []}


# save() has been removed.  All writes go through db.py.
# ---------------------------------------------------------------------------
# Profiles  (delegate to db.py)
# ---------------------------------------------------------------------------


def add_profile(profile_name: str, owner_name: str) -> None:
    """Add a profile, rejecting duplicate names (case-insensitive)."""
    from db import create_profile
    create_profile(profile_name, owner_name)


def update_profile(old_name: str, new_name: str, new_owner: str) -> None:
    """Rename/update a profile. Raises ValueError on empty/duplicate new name."""
    from db import get_profile_by_name, update_profile as _upd
    profile = get_profile_by_name(old_name)
    if profile is None:
        raise ValueError(f"Profile '{old_name}' not found")
    _upd(profile["id"], new_name, new_owner)


def delete_profile(profile_name: str) -> None:
    """Remove a profile (and its accounts) from storage."""
    from db import get_profile_by_name, delete_profile as _del
    profile = get_profile_by_name(profile_name)
    if profile is None:
        raise ValueError(f"Profile '{profile_name}' not found")
    _del(profile["id"])

# ---------------------------------------------------------------------------
# Accounts  (delegate to db.py)
# ---------------------------------------------------------------------------


def add_account(profile_name: str, bill_type: str, name: str,
                account_number: str) -> None:
    """Append an account to a profile's bill-type bucket and persist."""
    from db import add_account as _add_acc
    # db.add_account needs profile_id, not profile_name; resolve it
    from db import get_profile_by_name
    profile = get_profile_by_name(profile_name)
    if profile is None:
        raise ValueError(f"Profile '{profile_name}' not found")
    _add_acc(profile["id"], bill_type, name, account_number)


def get_accounts(profile_name: str, bill_type: str) -> list:
    """Return the list of accounts for a profile/bill-type combination."""
    from db import list_accounts as _list_acc, get_profile_by_name
    profile = get_profile_by_name(profile_name)
    if profile is None:
        return []
    return _list_acc(profile["id"], bill_type)


# ---------------------------------------------------------------------------
# Migration (unchanged — reads JSON, writes SQLite)
# ---------------------------------------------------------------------------


def _migrate_from_json_if_needed() -> None:
    """One-time migration from the old JSON storage (storage.py) to SQLite.

    Reads the JSON file via ``load()`` and copies profiles/accounts into
    the SQLite database.  After the first successful run the function returns
    immediately.
    """
    from db import _migrate_from_json_if_needed as _migrate_old
    _migrate_old()
