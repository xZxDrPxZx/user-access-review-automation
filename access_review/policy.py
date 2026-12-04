from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Tuple


@dataclass
class Policy:
    disable_within_days: int = 1
    role_admin_on: Dict[str, List[str]] = field(default_factory=dict)
    service_accounts: List[dict] = field(default_factory=list)
    admin_policy_arns: List[str] = field(
        default_factory=lambda: ["arn:aws:iam::aws:policy/AdministratorAccess"]
    )
    read_only_admin_roles: List[str] = field(default_factory=list)

    def admin_allowed(self, role: str, system: str) -> bool:
        return system in self.role_admin_on.get(role, [])

    def service_account(self, system: str, username: str):
        for sa in self.service_accounts:
            if sa["system"] == system and sa["account"].lower() == username.lower():
                return sa
        return None


def load_policy(path) -> Policy:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return Policy(
        disable_within_days=int(data.get("disable_within_days", 1)),
        role_admin_on={k: list(v.get("admin_on", [])) for k, v in data.get("role_entitlements", {}).items()},
        service_accounts=list(data.get("service_accounts", [])),
        admin_policy_arns=list(data.get("admin_policy_arns", Policy().admin_policy_arns)),
        read_only_admin_roles=[r.lower() for r in data.get("read_only_admin_roles", [])],
    )
