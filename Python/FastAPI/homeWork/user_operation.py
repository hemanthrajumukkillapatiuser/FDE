import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, status

app = FastAPI(title="User Operations API")
USERS_FILE = Path(__file__).resolve().parent.parent / "users.json"


def read_users() -> list[dict[str, Any]]:
    with USERS_FILE.open(encoding="utf-8") as file:
        users = json.load(file)

    if not isinstance(users, list) or any(not isinstance(user, dict) for user in users):
        raise ValueError(f"{USERS_FILE} must contain a JSON array of user objects")
    if any(
        not isinstance(user.get("id"), int) or isinstance(user.get("id"), bool)
        for user in users
    ):
        raise ValueError(f"Every user in {USERS_FILE} must have an integer id")

    return users


def write_users(users: list[dict[str, Any]]) -> None:
    USERS_FILE.write_text(
        json.dumps(users, indent=2) + "\n",
        encoding="utf-8",
    )


def find_user(users: list[dict[str, Any]], user_id: int) -> dict[str, Any]:
    for user in users:
        if user["id"] == user_id:
            return user
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")


@app.get("/users")
def get_users() -> list[dict[str, Any]]:
    return read_users()


@app.get("/users/{user_id}")
def get_user(user_id: int) -> dict[str, Any]:
    return find_user(read_users(), user_id)


@app.post("/users", status_code=status.HTTP_201_CREATED)
def create_user(payload: dict[str, Any]) -> dict[str, Any]:
    users = read_users()
    user = payload.copy()

    if "id" not in user:
        user["id"] = max((existing["id"] for existing in users), default=0) + 1
    elif not isinstance(user["id"], int) or isinstance(user["id"], bool):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="User id must be an integer",
        )
    elif any(existing["id"] == user["id"] for existing in users):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User id already exists",
        )

    users.append(user)
    write_users(users)
    return user


@app.put("/users/{user_id}")
def replace_user(user_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    users = read_users()
    user = find_user(users, user_id)
    replacement = {**payload, "id": user_id}
    users[users.index(user)] = replacement
    write_users(users)
    return replacement


@app.patch("/users/{user_id}")
def update_user(user_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    users = read_users()
    user = find_user(users, user_id)
    updated = {**user, **payload, "id": user_id}
    users[users.index(user)] = updated
    write_users(users)
    return updated


@app.delete("/users/{user_id}")
def delete_user(user_id: int) -> dict[str, Any]:
    users = read_users()
    user = find_user(users, user_id)
    users.remove(user)
    write_users(users)
    return user