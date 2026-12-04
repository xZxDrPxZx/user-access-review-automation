from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import List

from ..models import Account
from ..policy import Policy

TRUE = {"1", "true", "yes", "y"}


class ConnectorError(RuntimeError):
    pass


class Connector:
    """Base class. Subclasses implement parse() (raw export -> Accounts) and fetch_live() (API -> raw export).

    Offline mode reads either the connector's native JSON export shape, a normalized snapshot written by an
    earlier run (``{"normalized": true, "accounts": [...]}``), or a generic CSV
    (username,email,display_name,enabled,is_admin,privileges,account_type).
    """

    name = ""
    default_fixture = ""

    def __init__(self, policy: Policy):
        self.policy = policy

    # -- to be implemented -------------------------------------------------
    def parse(self, raw: dict) -> List[Account]:  # pragma: no cover - interface
        raise NotImplementedError

    def fetch_live(self) -> dict:  # pragma: no cover - interface
        raise NotImplementedError

    # -- shared ------------------------------------------------------------
    def load_offline(self, path) -> List[Account]:
        path = Path(path)
        if not path.exists():
            raise ConnectorError(f"{self.name}: offline file not found: {path}")
        if path.suffix.lower() == ".csv":
            return self._from_csv(path)
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("normalized"):
            return [self._account(**a) for a in data["accounts"]]
        return self.parse(data)

    def load_live(self) -> List[Account]:
        try:
            raw = self.fetch_live()
        except ConnectorError:
            raise
        except Exception as exc:  # SDK / network errors: report cleanly, never print credentials
            raise ConnectorError(f"{self.name}: live fetch failed ({type(exc).__name__}). Check credentials and permissions.") from exc
        return self.parse(raw)

    def _account(self, **kw) -> Account:
        kw["privileges"] = tuple(kw.get("privileges", ()))
        return Account(system=self.name, **kw)

    def _from_csv(self, path: Path) -> List[Account]:
        out = []
        with open(path, newline="", encoding="utf-8") as fh:
            lines = [ln for ln in fh if ln.strip() and not ln.lstrip().startswith("#")]
        for r in csv.DictReader(lines):
            out.append(
                Account(
                    system=self.name,
                    username=r["username"].strip(),
                    email=(r.get("email") or "").strip(),
                    display_name=(r.get("display_name") or "").strip(),
                    enabled=(r.get("enabled") or "true").strip().lower() in TRUE,
                    is_admin=(r.get("is_admin") or "false").strip().lower() in TRUE,
                    privileges=tuple(p.strip() for p in (r.get("privileges") or "").split(";") if p.strip()),
                    account_type=(r.get("account_type") or "user").strip(),
                )
            )
        return out
