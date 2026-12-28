import json, os
from contextvars import ContextVar

_role = ContextVar("role", default=os.getenv("MAINTIDOC_ROLE"))


def set_role(role):
    _role.set(role)


def get_role():
    return _role.get()


def authenticate(key):
    with open("users.json", encoding="utf-8-sig") as f:
        return json.load(f).get(key or "")
