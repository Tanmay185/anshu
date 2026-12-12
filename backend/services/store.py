"""Persistent JSON-backed data store for SENTINEL."""

import json
from pathlib import Path
from threading import Lock
from typing import Any, Dict

from data.seed_data import generate_initial_database

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "db.json"
_STORE_LOCK = Lock()


def load_db() -> Dict[str, Any]:
    with _STORE_LOCK:
        if not DATA_FILE.exists():
            db = generate_initial_database()
            DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
            DATA_FILE.write_text(json.dumps(db, indent=2), encoding="utf-8")
            return db
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def save_db(db: Dict[str, Any]) -> None:
    with _STORE_LOCK:
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        DATA_FILE.write_text(json.dumps(db, indent=2), encoding="utf-8")


def reset_db() -> Dict[str, Any]:
    with _STORE_LOCK:
        db = generate_initial_database()
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        DATA_FILE.write_text(json.dumps(db, indent=2), encoding="utf-8")
        return db
