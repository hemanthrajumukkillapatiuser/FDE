"""
FastAPI User Management API - SQLite edition.

Run from the Python/FastAPI folder:
    python3 -m pip install -r requirements.txt
    python3 -m uvicorn homeWork.user_operation:app --host 127.0.0.1 --port 8000 --reload

Then open http://127.0.0.1:8000/docs
"""

import json
import sqlite3
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path

from fastapi import Body, FastAPI, HTTPException

# =====================================================================
# 1. PATHS - built from THIS file's location, so they work no matter
#    which folder you start uvicorn from.
# =====================================================================
HOMEWORK_DIR = Path(__file__).resolve().parent        # .../FastAPI/homeWork
DB_PATH = HOMEWORK_DIR / "users.db"                   # .../FastAPI/homeWork/users.db
LEGACY_JSON_PATH = HOMEWORK_DIR.parent / "users.json" # .../FastAPI/users.json

IMPORT_FLAG = "legacy_import_done"


# =====================================================================
# 2. CONNECTION HELPER - open, commit on success, rollback on error,
#    ALWAYS close. Every route uses:  with get_db() as connection:
# =====================================================================
@contextmanager
def get_db():
    connection = sqlite3.connect(DB_PATH)
    try:
        yield connection          # route code runs here
        connection.commit()       # no error -> save changes to disk
    except Exception:
        connection.rollback()     # error (incl. HTTPException) -> undo
        raise
    finally:
        connection.close()        # always runs


# =====================================================================
# 3. SCHEMA + ONE-TIME LEGACY IMPORT
# =====================================================================
def create_schema(connection):
    connection.execute(
        "CREATE TABLE IF NOT EXISTS users "
        "(id INTEGER PRIMARY KEY, userobject TEXT NOT NULL)"
    )
    connection.execute(
        "CREATE TABLE IF NOT EXISTS app_settings_legacy "
        "(setting_key TEXT PRIMARY KEY, setting_value TEXT NOT NULL)"
    )


def is_valid_id(value):
    # bool is a subclass of int in Python (True == 1), so exclude it.
    return isinstance(value, int) and not isinstance(value, bool)


def load_legacy_users():
    if not LEGACY_JSON_PATH.exists():
        return []                                   # import is optional
    with LEGACY_JSON_PATH.open(encoding="utf-8") as file:
        data = json.load(file)
    if isinstance(data, dict):                      # supports {"users": [...]}
        data = data.get("users", [])
    return [u for u in data if isinstance(u, dict) and is_valid_id(u.get("id"))]


def import_legacy_once(connection):
    # Step D: has the import already run?
    row = connection.execute(
        "SELECT setting_value FROM app_settings_legacy WHERE setting_key = ?",
        (IMPORT_FLAG,),
    ).fetchone()
    if row is not None:
        return                                      # yes -> never import again

    # Step F: only fill a NEW, EMPTY database.
    user_count = connection.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if user_count == 0:
        for user in load_legacy_users():
            connection.execute(
                "INSERT OR IGNORE INTO users (id, userobject) VALUES (?, ?)",
                (user["id"], json.dumps(user)),
            )

    # Save the flag so a deleted user never comes back from users.json.
    connection.execute(
        "INSERT INTO app_settings_legacy (setting_key, setting_value) VALUES (?, ?)",
        (IMPORT_FLAG, "yes"),
    )


# =====================================================================
# 4. LIFESPAN - runs once at startup (above yield) and shutdown (below)
# =====================================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    with get_db() as connection:       # E: connect   (commit + close: automatic)
        create_schema(connection)      # B + G: create both tables
        import_legacy_once(connection) # D + F: one-time import
    yield
    # Nothing to close here: every request opens and closes its own connection.


app = FastAPI(title="User Management API (SQLite)", lifespan=lifespan)


# =====================================================================
# 5. SMALL HELPERS
# =====================================================================
def fetch_user(connection, user_id):
    row = connection.execute(
        "SELECT userobject FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")
    return json.loads(row[0])          # TEXT -> dict (nested values intact)


def save_user(connection, user_id, user):
    connection.execute(
        "UPDATE users SET userobject = ? WHERE id = ?",
        (json.dumps(user), user_id),
    )


# =====================================================================
# 6. ROUTES
#    user_id: int  -> FastAPI returns 422 automatically for /users/abc
#    user: dict    -> accepts ANY JSON object, so extra fields are kept
# =====================================================================
@app.get("/users")
def list_users():
    with get_db() as connection:
        rows = connection.execute(
            "SELECT userobject FROM users ORDER BY id"
        ).fetchall()
    return [json.loads(row[0]) for row in rows]


@app.get("/users/{user_id}")
def get_user(user_id: int):
    with get_db() as connection:
        return fetch_user(connection, user_id)


@app.post("/users", status_code=201)
def create_user(user: dict = Body(...)):
    with get_db() as connection:
        if user.get("id") is None:
            next_id = connection.execute(
                "SELECT COALESCE(MAX(id), 0) + 1 FROM users"
            ).fetchone()[0]
            user = {"id": next_id, **{k: v for k, v in user.items() if k != "id"}}
        elif not is_valid_id(user["id"]):
            raise HTTPException(status_code=422, detail="id must be an integer")

        try:
            connection.execute(
                "INSERT INTO users (id, userobject) VALUES (?, ?)",
                (user["id"], json.dumps(user)),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(
                status_code=409, detail=f"User {user['id']} already exists"
            ) from None
    return user


@app.put("/users/{user_id}")
def replace_user(user_id: int, user: dict = Body(...)):
    new_user = dict(user)
    new_user["id"] = user_id                       # path ID is authoritative
    with get_db() as connection:
        fetch_user(connection, user_id)            # 404 if missing
        save_user(connection, user_id, new_user)
    return new_user


@app.patch("/users/{user_id}")
def update_user(user_id: int, changes: dict = Body(...)):
    with get_db() as connection:
        existing = fetch_user(connection, user_id) # 404 if missing
        updated = {**existing, **changes}          # sent fields win, others kept
        updated["id"] = user_id                    # ID can't be changed by PATCH
        save_user(connection, user_id, updated)
    return updated


@app.delete("/users/{user_id}")
def delete_user(user_id: int):
    with get_db() as connection:
        deleted = fetch_user(connection, user_id)  # read FIRST so we can return it
        connection.execute("DELETE FROM users WHERE id = ?", (user_id,))
    return deleted