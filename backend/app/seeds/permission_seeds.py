"""Compatibility adapter for legacy production permission importers."""

from app.seeds.auth_catalog import PERMISSIONS, ROLES

PRODUCTION_PERMISSIONS = [
    {"module": module, "code": code, "name": name, "description": name}
    for module, code, name in PERMISSIONS
    if module == "manufacturing"
]

DEFAULT_ROLES = [
    {
        "name": name,
        "description": description,
        "permissions": patterns,
    }
    for _, (name, description, patterns) in ROLES.items()
    if name in {"Production Manager", "Planner", "Operator"}
]
