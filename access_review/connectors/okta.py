from __future__ import annotations

import os
from typing import List

from ..models import Account
from .base import Connector, ConnectorError

ENABLED_STATUSES = {"ACTIVE", "PROVISIONED", "RECOVERY", "PASSWORD_EXPIRED", "LOCKED_OUT"}


class OktaConnector(Connector):
    """Okta (developer tenant) users and administrator roles (read-only API calls).

    Offline input: ``{"users": [...GET /api/v1/users...], "roles_by_user": {"<user id>": ["SUPER_ADMIN", ...]}}``.
    SUSPENDED / DEPROVISIONED / STAGED users are 'disabled'. Roles listed in policy.read_only_admin_roles do not
    count as admin.
    """

    name = "okta"
    default_fixture = "data/fixtures/okta_users.fake.json"

    def parse(self, raw: dict) -> List[Account]:
        ro = set(self.policy.read_only_admin_roles)
        accounts = []
        for u in raw.get("users", []):
            prof = u.get("profile", {})
            roles = raw.get("roles_by_user", {}).get(u["id"], [])
            privs = tuple(roles)
            admin = any(r.lower() not in ro for r in roles)
            name = (prof.get("firstName", "") + " " + prof.get("lastName", "")).strip()
            accounts.append(
                Account(
                    system=self.name,
                    username=prof.get("login", u["id"]),
                    email=prof.get("email", ""),
                    display_name=name,
                    enabled=u.get("status") in ENABLED_STATUSES,
                    is_admin=admin,
                    privileges=privs,
                )
            )
        return accounts

    def fetch_live(self, session=None, org_url=None, token=None) -> dict:
        org_url = (org_url or os.environ.get("OKTA_ORG_URL", "")).rstrip("/")
        token = token or os.environ.get("OKTA_API_TOKEN")
        if not org_url or not token:
            raise ConnectorError("okta live mode needs OKTA_ORG_URL and OKTA_API_TOKEN environment variables")
        if session is None:
            import requests

            session = requests.Session()
        headers = {"Authorization": f"SSWS {token}", "Accept": "application/json"}

        def get(url, params=None):
            resp = session.get(url, headers=headers, params=params, timeout=30)
            if resp.status_code != 200:
                raise ConnectorError(f"okta: GET {url} returned HTTP {resp.status_code}")
            return resp

        users, url, params = [], f"{org_url}/api/v1/users", {"limit": 200}
        while url:
            resp = get(url, params)
            users += resp.json()
            url = resp.links.get("next", {}).get("url")
            params = None
        roles_by_user = {}
        for u in users:
            roles = get(f"{org_url}/api/v1/users/{u['id']}/roles").json()
            if roles:
                roles_by_user[u["id"]] = [r["type"] for r in roles]
        return {"users": users, "roles_by_user": roles_by_user}
