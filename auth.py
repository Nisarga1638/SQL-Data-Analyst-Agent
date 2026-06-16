"""Mock user and dataset access control for the prototype."""   

from __future__ import annotations

from copy import deepcopy
from typing import Any


DEFAULT_USERS: dict[str, dict[str, Any]] = {
    "admin": {
        "username": "admin",
        "display_name": "Admin",
        "role": "Admin",
        "access": ["Sales Data", "Inventory Data", "Customer Data", "Finance Data"],
    },
    "sales_user": {
        "username": "sales_user",
        "display_name": "Sales Manager",
        "role": "Business User",
        "access": ["Sales Data", "Customer Data"],
    },
    "finance_user": {
        "username": "finance_user",
        "display_name": "Finance User",
        "role": "Business User",
        "access": ["Finance Data", "Sales Data"],
    },
    "ops_user": {
        "username": "ops_user",
        "display_name": "Operations User",
        "role": "Business User",
        "access": ["Inventory Data", "Sales Data"],
    },
}


def get_default_users() -> dict[str, dict[str, Any]]:
    return deepcopy(DEFAULT_USERS)


def get_user(users: dict[str, dict[str, Any]], username: str) -> dict[str, Any]:
    return users[username]


def is_admin(user: dict[str, Any]) -> bool:
    return user.get("role") == "Admin"


def get_authorized_datasets(user: dict[str, Any], kb: dict[str, dict[str, Any]]) -> list[str]:
    if is_admin(user):
        return list(kb.keys())
    return [dataset for dataset in user.get("access", []) if dataset in kb]


def can_access_dataset(user: dict[str, Any], dataset_name: str, kb: dict[str, dict[str, Any]]) -> bool:
    return dataset_name in get_authorized_datasets(user, kb)


def set_dataset_access(
    users: dict[str, dict[str, Any]],
    username: str,
    dataset_name: str,
    allowed: bool,
) -> None:
    if username not in users or users[username].get("role") == "Admin":
        return
    access = set(users[username].get("access", []))
    if allowed:
        access.add(dataset_name)
    else:
        access.discard(dataset_name)
    users[username]["access"] = sorted(access)
