"""Compare system accounts to the HR roster and produce AC-2 / AC-2(3) findings."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List

from .models import Account, Finding, HRRecord, InventoryRow
from .policy import Policy
from .roster import build_index

AC2 = "AC-2"
AC23 = "AC-2(3)"

TYPE_ORDER = {"TERMINATED_ACTIVE": 0, "EXCESS_ADMIN": 1, "ORPHANED": 2}
SEVERITY_ORDER = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}


@dataclass
class Result:
    as_of: date
    findings: List[Finding] = field(default_factory=list)
    inventory: Dict[str, List[InventoryRow]] = field(default_factory=dict)


def analyze(accounts_by_system: Dict[str, List[Account]], roster: List[HRRecord], policy: Policy, as_of: date) -> Result:
    index = build_index(roster)
    result = Result(as_of=as_of)
    for system in sorted(accounts_by_system):
        rows: List[InventoryRow] = []
        raw: List[Finding] = []
        for acct in sorted(accounts_by_system[system], key=lambda a: a.username.lower()):
            hr = next((index[k] for k in acct.keys() if k in index), None)
            row = InventoryRow(account=acct, hr=hr, disposition="OK")
            found = _check(acct, hr, policy, as_of)
            if found:
                raw += found
                row.disposition = "EXCEPTION"
            elif hr is None:
                sa = policy.service_account(system, acct.username)
                row.disposition = "OK - documented service account" if sa else "OK"
            elif hr.terminated and not acct.enabled:
                row.disposition = "OK - terminated user, account disabled"
            rows.append(row)
            row._pending = found  # type: ignore[attr-defined]
        # assign deterministic IDs per system
        raw.sort(key=lambda f: (TYPE_ORDER[f.finding_type], SEVERITY_ORDER[f.severity], f.account.lower()))
        for n, f in enumerate(raw, 1):
            f.finding_id = f"UAR-{system.upper()}-{n:03d}"
        for row in rows:
            pend = getattr(row, "_pending", [])
            row.finding_ids = [f.finding_id for f in pend]
            del row._pending  # type: ignore[attr-defined]
        result.findings += raw
        result.inventory[system] = rows
    return result


def _check(acct: Account, hr, policy: Policy, as_of: date) -> List[Finding]:
    out: List[Finding] = []
    sysname = acct.system

    def mk(ftype, sev, control, detail, rec):
        return Finding(
            finding_id="",
            system=sysname,
            account=acct.username,
            finding_type=ftype,
            severity=sev,
            control=control,
            hr_employee_id=hr.employee_id if hr else "(no HR match)",
            hr_status=hr.status if hr else "(none)",
            hr_role=hr.role if hr else "(none)",
            detail=detail,
            recommendation=rec,
        )

    if hr is None:
        if policy.service_account(sysname, acct.username):
            return out  # documented, owned service account: not an exception
        if not acct.enabled:
            out.append(
                mk("ORPHANED", "Low", f"{AC2}; {AC23}",
                   "Disabled account with no matching HR record.",
                   "Confirm the account is no longer needed and remove it.")
            )
        elif acct.is_admin:
            out.append(
                mk("ORPHANED", "High", f"{AC2}; {AC23}",
                   f"Enabled administrator account with no matching HR record ({', '.join(acct.privileges) or 'admin'}).",
                   "Identify an owner or disable the account (AC-2(3): no longer associated with a user); document the decision.")
            )
        else:
            out.append(
                mk("ORPHANED", "Medium", f"{AC2}; {AC23}",
                   "Enabled account with no matching HR record and no documented service-account owner.",
                   "Identify an owner or disable the account (AC-2(3)); if it is a service account, add it to the policy allowlist with an owner.")
            )
        return out

    if hr.terminated:
        if acct.enabled:
            days = (as_of - hr.termination_date).days if hr.termination_date else None
            when = f"terminated {hr.termination_date.isoformat()}" if hr.termination_date else "terminated (date missing)"
            within = days is not None and days <= policy.disable_within_days
            if within:
                out.append(
                    mk("TERMINATED_ACTIVE", "Low", AC23,
                       f"HR shows user {when}; account still enabled but within the {policy.disable_within_days}-day disable window ({days} day(s) elapsed).",
                       "Disable before the window closes and keep the ticket as evidence.")
                )
            else:
                sev = "Critical" if acct.is_admin else "High"
                elapsed = f"{days} days after termination" if days is not None else "termination date missing"
                admin_note = " The account holds administrator rights." if acct.is_admin else ""
                out.append(
                    mk("TERMINATED_ACTIVE", sev, f"{AC23}; {AC2}",
                       f"HR shows user {when}; account is still enabled ({elapsed}; window is {policy.disable_within_days} day(s)).{admin_note}",
                       "Disable the account now, review activity since the termination date, then remove it per the offboarding SOP.")
                )
        return out  # terminated users are never also reported as excess admin

    if acct.is_admin and not policy.admin_allowed(hr.role, sysname):
        out.append(
            mk("EXCESS_ADMIN", "Medium", AC2,
               f"Administrator rights ({', '.join(acct.privileges) or 'admin'}) not permitted for HR role '{hr.role}' on {sysname}.",
               "Remove the administrator rights or document an approved exception (role change, break-glass, time-boxed elevation).")
        )
    return out
