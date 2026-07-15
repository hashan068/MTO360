"""Source-controlled Keycloak realm invariants required by backend OIDC validation."""

from __future__ import annotations

import json
from pathlib import Path


def test_web_client_emits_stable_subject_audience_and_groups() -> None:
    realm_path = Path(__file__).parents[2] / "ops" / "keycloak" / "mto360-realm.json"
    realm = json.loads(realm_path.read_text(encoding="utf-8"))
    client = next(item for item in realm["clients"] if item["clientId"] == "mto360-web")

    # Keycloak 26 supplies the standard `sub` mapper through its built-in
    # `basic` client scope. Omitting it produces valid tokens that cannot be
    # bound safely to an immutable MTO360 external identity.
    assert "basic" in client["defaultClientScopes"]

    mappers = {item["name"]: item for item in client["protocolMappers"]}
    audience = mappers["mto360-api-audience"]["config"]
    assert audience["included.custom.audience"] == "mto360-api"
    assert audience["access.token.claim"] == "true"

    groups = mappers["groups"]["config"]
    assert groups["claim.name"] == "groups"
    assert groups["full.path"] == "true"
    assert groups["access.token.claim"] == "true"
