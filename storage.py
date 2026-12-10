"""Persistent JSON storage.

Data lives in Flet's per-app durable storage directory (``FLET_APP_STORAGE_DATA``)
rather than the working directory, so it is private to the app on every
platform (desktop, web, Android).

Data shape:
    {
      "profiles": [
        {
          "profile_name": str,
          "owner_name": str,
          "accounts": {
            "gas":       [{"name": str, "account_number": str}, ...],
            "electricity": [...],
            "internet":  [...],
          },
        },
        ...
      ],
      "settings": {"theme": "system" | "light" | "dark"}
    }
"""

import json
import os
from pathlib import Path

DATA_FILENAME = "data.json"


def data_path() -> str:
    """Full path to the data file, falling back to ~/.billbox_data/data.json."""
    base = os.getenv("FLET_APP_STORAGE_DATA")
    folder = Path(base) if base else Path.home() / ".billbox_data"
    folder.mkdir(parents=True, exist_ok=True)
    return str(folder / DATA_FILENAME)


# ---------------------------------------------------------------------------
# Load / save
# ---------------------------------------------------------------------------


def load() -> dict:
    """Read the data file. Returns {"profiles": []} on any missing/invalid file."""
    try:
        with open(data_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict) and "profiles" in data:
                return data
    except Exception:
        pass
    return {"profiles": []}


def save(data: dict) -> None:
    """Write the data structure to the JSON file."""
    with open(data_path(), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


# ---------------------------------------------------------------------------
# Profiles
# ---------------------------------------------------------------------------


def add_profile(profile_name: str, owner_name: str) -> None:
    """Add a profile, rejecting duplicate names (case-insensitive)."""
    name = (profile_name or "").strip()
    if not name:
        raise ValueError("Profile name cannot be empty")
    data = load()
    if any(p["profile_name"].lower() == name.lower() for p in data["profiles"]):
        raise ValueError(f"A profile named '{name}' already exists")
    data["profiles"].append(
        {
            "profile_name": name,
            "owner_name": owner_name,
            "accounts": {"gas": [], "electricity": [], "internet": []},
        }
    )
    save(data)


def update_profile(old_name: str, new_name: str, new_owner: str) -> None:
    """Rename/update a profile. Raises ValueError on empty/duplicate new name."""
    old = (old_name or "").strip()
    name = (new_name or "").strip()
    owner = (new_owner or "").strip()
    if not name:
        raise ValueError("Profile name cannot be empty")
    if not owner:
        raise ValueError("Owner name cannot be empty")
    data = load()
    target = None
    for p in data["profiles"]:
        if p["profile_name"].lower() == old.lower():
            target = p
            break
    if target is None:
        raise ValueError(f"Profile '{old_name}' not found")
    if any(p["profile_name"].lower() == name.lower() and p is not target
           for p in data["profiles"]):
        raise ValueError(f"A profile named '{name}' already exists")
    target["profile_name"] = name
    target["owner_name"] = owner
    save(data)


def delete_profile(profile_name: str) -> None:
    """Remove a profile (and its accounts) from storage."""
    name = (profile_name or "").strip()
    data = load()
    data["profiles"] = [p for p in data["profiles"]
                        if p["profile_name"].lower() != name.lower()]
    save(data)


def get_profile(profile_name: str) -> dict | None:
    """Return the profile with a matching name (case-insensitive), or None."""
    name = (profile_name or "").strip()
    if not name:
        return None
    for p in load()["profiles"]:
        if p["profile_name"].lower() == name.lower():
            return p
    return None


def _get_bucket(data: dict, profile_name: str, bill_type: str) -> list:
    name = (profile_name or "").strip()
    for p in data["profiles"]:
        if p["profile_name"].lower() == name.lower():
            return p["accounts"].setdefault(bill_type, [])
    raise KeyError(f"Profile '{profile_name}' not found")


# ---------------------------------------------------------------------------
# Accounts
# ---------------------------------------------------------------------------


def add_account(profile_name: str, bill_type: str, name: str,
                account_number: str) -> None:
    """Append an account to a profile's bill-type bucket and persist."""
    data = load()
    bucket = _get_bucket(data, profile_name, bill_type)
    bucket.append({"name": name, "account_number": account_number})
    save(data)


def get_accounts(profile_name: str, bill_type: str) -> list:
    """Return the list of accounts for a profile/bill-type combination."""
    profile = get_profile(profile_name)
    if profile is None:
        return []
    return profile["accounts"].get(bill_type, [])


def delete_account(profile_name: str, bill_type: str, account_number: str) -> None:
    """Remove an account from a profile's bill-type bucket and persist."""
    data = load()
    bucket = _get_bucket(data, profile_name, bill_type)
    # Filter out the account with matching account_number (case-insensitive)
    bucket[:] = [a for a in bucket if a["account_number"].lower() != account_number.lower()]
    save(data)
