from __future__ import annotations

import os
from typing import List

from ..models import Account
from .base import Connector, ConnectorError

API = "https://api.github.com"


class GithubOrgConnector(Connector):
    """GitHub organization members, owners and outside collaborators (REST API, read-only).

    Offline input: ``{"org": "...", "members": [...], "admins": [...], "outside_collaborators": [...]}`` where
    each list is the JSON returned by GET /orgs/{org}/members, /orgs/{org}/members?role=admin and
    /orgs/{org}/outside_collaborators.
    """

    name = "github"
    default_fixture = "data/fixtures/github_org.fake.json"

    def parse(self, raw: dict) -> List[Account]:
        admins = {m["login"].lower() for m in raw.get("admins", [])}
        accounts = []
        for m in raw.get("members", []):
            is_admin = m["login"].lower() in admins
            accounts.append(
                Account(
                    system=self.name,
                    username=m["login"],
                    is_admin=is_admin,
                    privileges=("org-owner",) if is_admin else ("org-member",),
                    account_type="user",
                )
            )
        # owners are also returned by role=all; make sure none are lost if the member list was filtered
        known = {a.username.lower() for a in accounts}
        for m in raw.get("admins", []):
            if m["login"].lower() not in known:
                accounts.append(
                    Account(self.name, m["login"], is_admin=True, privileges=("org-owner",))
                )
        for m in raw.get("outside_collaborators", []):
            accounts.append(
                Account(
                    system=self.name,
                    username=m["login"],
                    privileges=("outside-collaborator",),
                    account_type="outside-collaborator",
                )
            )
        return accounts

    def fetch_live(self, session=None, token=None, org=None) -> dict:
        token = token or os.environ.get("GITHUB_TOKEN")
        org = org or os.environ.get("GITHUB_ORG")
        if not token or not org:
            raise ConnectorError("github live mode needs GITHUB_TOKEN and GITHUB_ORG environment variables")
        if session is None:
            import requests

            session = requests.Session()
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

        def paged(path, params=None):
            out, page = [], 1
            while True:
                q = {"per_page": 100, "page": page, **(params or {})}
                resp = session.get(f"{API}{path}", headers=headers, params=q, timeout=30)
                if resp.status_code != 200:
                    raise ConnectorError(f"github: GET {path} returned HTTP {resp.status_code}")
                items = resp.json()
                out += items
                if len(items) < 100:
                    return out
                page += 1

        return {
            "org": org,
            "members": paged(f"/orgs/{org}/members", {"role": "all"}),
            "admins": paged(f"/orgs/{org}/members", {"role": "admin"}),
            "outside_collaborators": paged(f"/orgs/{org}/outside_collaborators"),
        }
