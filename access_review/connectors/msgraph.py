from __future__ import annotations

import os
from typing import List

from ..models import Account
from .base import Connector, ConnectorError

GRAPH = "https://graph.microsoft.com/v1.0"


class MsGraphConnector(Connector):
    """Microsoft 365 / Entra ID users and directory-role members (Microsoft Graph, read-only).

    Offline input: ``{"users": [...GET /users...], "directory_roles": [{"displayName": ..., "members": [{"id": ...}]}]}``.
    Directory roles named in policy.read_only_admin_roles (e.g. Global Reader) do not count as admin.
    """

    name = "msgraph"
    default_fixture = "data/fixtures/msgraph_users.fake.json"

    def parse(self, raw: dict) -> List[Account]:
        ro = set(self.policy.read_only_admin_roles)
        roles_by_id = {}
        for role in raw.get("directory_roles", []):
            for m in role.get("members", []):
                roles_by_id.setdefault(m["id"], []).append(role["displayName"])
        accounts = []
        for u in raw.get("users", []):
            roles = roles_by_id.get(u["id"], [])
            accounts.append(
                Account(
                    system=self.name,
                    username=u.get("userPrincipalName", u["id"]),
                    email=u.get("mail") or u.get("userPrincipalName", ""),
                    display_name=u.get("displayName", ""),
                    enabled=bool(u.get("accountEnabled", True)),
                    is_admin=any(r.lower() not in ro for r in roles),
                    privileges=tuple(roles),
                    account_type="guest" if u.get("userType") == "Guest" else "user",
                )
            )
        return accounts

    def fetch_live(self, session=None, tenant=None, client_id=None, client_secret=None) -> dict:
        tenant = tenant or os.environ.get("MSGRAPH_TENANT_ID")
        client_id = client_id or os.environ.get("MSGRAPH_CLIENT_ID")
        client_secret = client_secret or os.environ.get("MSGRAPH_CLIENT_SECRET")
        if not (tenant and client_id and client_secret):
            raise ConnectorError(
                "msgraph live mode needs MSGRAPH_TENANT_ID, MSGRAPH_CLIENT_ID and MSGRAPH_CLIENT_SECRET"
            )
        if session is None:
            import requests

            session = requests.Session()
        tok = session.post(
            f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token",
            data={
                "grant_type": "client_credentials",
                "client_id": client_id,
                "client_secret": client_secret,
                "scope": "https://graph.microsoft.com/.default",
            },
            timeout=30,
        )
        if tok.status_code != 200:
            raise ConnectorError(f"msgraph: token request returned HTTP {tok.status_code}")
        headers = {"Authorization": f"Bearer {tok.json()['access_token']}"}

        def paged(url, params=None):
            out = []
            while url:
                resp = session.get(url, headers=headers, params=params, timeout=30)
                if resp.status_code != 200:
                    raise ConnectorError(f"msgraph: GET {url} returned HTTP {resp.status_code}")
                body = resp.json()
                out += body.get("value", [])
                url, params = body.get("@odata.nextLink"), None
            return out

        users = paged(
            f"{GRAPH}/users",
            {"$select": "id,displayName,userPrincipalName,mail,accountEnabled,userType", "$top": 999},
        )
        roles = []
        for role in paged(f"{GRAPH}/directoryRoles"):
            members = paged(f"{GRAPH}/directoryRoles/{role['id']}/members", {"$select": "id"})
            roles.append({"displayName": role["displayName"], "members": [{"id": m["id"]} for m in members]})
        return {"users": users, "directory_roles": roles}
