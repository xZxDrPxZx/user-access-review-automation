from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Optional, Tuple


@dataclass(frozen=True)
class Account:
    """One account on one system, normalized across connectors."""

    system: str
    username: str
    email: str = ""
    display_name: str = ""
    enabled: bool = True
    is_admin: bool = False
    privileges: Tuple[str, ...] = ()
    account_type: str = "user"  # user | guest | outside-collaborator | iam-user ...

    def keys(self) -> list:
        """Identifiers used to match this account to an HR record (normalized)."""
        out = []
        for raw in (self.email, self.username):
            if raw:
                out.append(normalize_id(raw))
                out.append(normalize_id(raw.split("@")[0]))
        return list(dict.fromkeys(k for k in out if k))

    def to_dict(self) -> dict:
        return {
            "username": self.username,
            "email": self.email,
            "display_name": self.display_name,
            "enabled": self.enabled,
            "is_admin": self.is_admin,
            "privileges": list(self.privileges),
            "account_type": self.account_type,
        }


@dataclass(frozen=True)
class HRRecord:
    employee_id: str
    full_name: str
    username: str
    email: str
    role: str
    status: str  # active | terminated
    termination_date: Optional[date] = None
    department: str = ""
    job_title: str = ""
    alt_ids: Tuple[str, ...] = ()

    @property
    def terminated(self) -> bool:
        return self.status.lower() == "terminated"

    def keys(self) -> list:
        out = []
        for raw in (self.email, self.username, *self.alt_ids):
            if raw:
                out.append(normalize_id(raw))
                out.append(normalize_id(raw.split("@")[0]))
        return list(dict.fromkeys(k for k in out if k))


@dataclass
class Finding:
    finding_id: str
    system: str
    account: str
    finding_type: str  # TERMINATED_ACTIVE | EXCESS_ADMIN | ORPHANED
    severity: str  # Critical | High | Medium | Low
    control: str
    hr_employee_id: str
    hr_status: str
    hr_role: str
    detail: str
    recommendation: str


@dataclass
class InventoryRow:
    account: Account
    hr: Optional[HRRecord]
    disposition: str
    finding_ids: list = field(default_factory=list)


def normalize_id(value: str) -> str:
    """Lowercase and treat '.', '-', '_' and spaces as the same separator."""
    v = value.strip().lower()
    for ch in ("-", "_", " "):
        v = v.replace(ch, ".")
    return v
