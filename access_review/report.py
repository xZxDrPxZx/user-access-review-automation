"""Write the exceptions report, per-system sign-off packets, CSV, accounts snapshots and a manifest."""
from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Dict, List

from . import __version__
from .analysis import Result
from .models import Finding

CSV_FIELDS = [
    "finding_id", "system", "account", "finding_type", "severity", "control",
    "hr_employee_id", "hr_status", "hr_role", "detail", "recommendation",
]

TYPE_TITLES = {
    "TERMINATED_ACTIVE": "Terminated user still has access",
    "EXCESS_ADMIN": "Administrator rights exceed HR role entitlement",
    "ORPHANED": "Orphaned account (no HR match)",
}

SYSTEM_TITLES = {
    "aws": "AWS IAM",
    "github": "GitHub organization",
    "okta": "Okta",
    "msgraph": "Microsoft 365 / Entra ID (Graph)",
}


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _display(src: str) -> str:
    root = Path(__file__).resolve().parent.parent
    try:
        return Path(src).resolve().relative_to(root).as_posix()
    except ValueError:
        return src


def _esc(s: str) -> str:
    return str(s).replace("|", "\\|")


def write_all(result: Result, out_dir, modes: Dict[str, str], sources: Dict[str, str],
              roster_path, policy_path, roster_label: str, fake_data: bool) -> List[Path]:
    out = Path(out_dir)
    (out / "signoff").mkdir(parents=True, exist_ok=True)
    (out / "evidence").mkdir(parents=True, exist_ok=True)
    written = []

    def w(rel: str, text: str):
        p = out / rel
        p.write_text(text, encoding="utf-8", newline="\n")
        written.append(p)

    # evidence snapshots (normalized accounts; replayable with --offline <system>=<file>)
    for system, rows in result.inventory.items():
        snap = {"normalized": True, "system": system, "accounts": [r.account.to_dict() for r in rows]}
        for a in snap["accounts"]:
            a.pop("system", None)
        w(f"evidence/{system}_accounts.json", json.dumps(snap, indent=2) + "\n")

    # CSV
    csv_path = out / "exceptions.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=CSV_FIELDS, lineterminator="\n")
        wr.writeheader()
        for f in result.findings:
            wr.writerow({k: getattr(f, k) for k in CSV_FIELDS})
    written.append(csv_path)

    w("exceptions_report.md", _exceptions_md(result, modes, roster_label, fake_data))
    for system in result.inventory:
        w(f"signoff/{system}_signoff.md", _signoff_md(system, result, modes[system], roster_label, fake_data))

    manifest = {
        "tool": "user-access-review-automation",
        "version": __version__,
        "as_of": result.as_of.isoformat(),
        "fake_data": fake_data,
        "inputs": {
            "hr_roster": {"path": roster_label, "sha256": sha256(roster_path)},
            "policy": {"path": "config/policy.json", "sha256": sha256(policy_path)},
            "systems": {
                s: {
                    "mode": modes[s],
                    "source": _display(sources[s]),
                    "source_sha256": sha256(sources[s]) if modes[s] == "offline" and Path(sources[s]).exists() else None,
                    "accounts": len(result.inventory[s]),
                }
                for s in result.inventory
            },
        },
        "summary": {
            "exceptions": len(result.findings),
            "by_type": dict(sorted(Counter(f.finding_type for f in result.findings).items())),
            "by_severity": dict(sorted(Counter(f.severity for f in result.findings).items())),
        },
    }
    w("manifest.json", json.dumps(manifest, indent=2) + "\n")
    return written


def _banner(fake: bool) -> str:
    if fake:
        return "> **FAKE SAMPLE DATA.** Every person, account and finding below is fictional (generated from `data/*.fake.*`). Nothing here is from a real system.\n\n"
    return "> **Generated from live system data. Contains personal data. Handle per your records policy; do not publish.**\n\n"


def _exceptions_md(result: Result, modes, roster_label, fake) -> str:
    L = ["# Access Review Exceptions Report\n", _banner(fake)]
    L.append(f"**As-of date:** {result.as_of.isoformat()}  \n**HR roster:** `{roster_label}`  \n")
    L.append("**Control mapping:** NIST SP 800-53 Rev. 5 **AC-2** (Account Management, including the account review) and **AC-2(3)** (Disable Accounts)\n")
    L.append("\n## Scope and result\n")
    L.append("| System | Mode | Accounts reviewed | Exceptions |\n| --- | --- | --- | --- |")
    for s, rows in result.inventory.items():
        n = sum(1 for f in result.findings if f.system == s)
        L.append(f"| {SYSTEM_TITLES.get(s, s)} | {modes[s]} | {len(rows)} | {n} |")
    L.append(f"| **Total** | | **{sum(len(r) for r in result.inventory.values())}** | **{len(result.findings)}** |\n")
    by_type = Counter(f.finding_type for f in result.findings)
    by_sev = Counter(f.severity for f in result.findings)
    L.append("**By type:** " + (", ".join(f"{TYPE_TITLES[t]}: {by_type[t]}" for t in TYPE_TITLES if by_type[t]) or "none") + "  ")
    L.append("**By severity:** " + (", ".join(f"{s}: {by_sev[s]}" for s in ("Critical", "High", "Medium", "Low") if by_sev[s]) or "none") + "\n")
    for ftype, title in TYPE_TITLES.items():
        items = [f for f in result.findings if f.finding_type == ftype]
        if not items:
            continue
        L.append(f"\n## {title} ({items[0].control.split(';')[0]})\n")
        L.append("| ID | System | Account | Severity | HR status / role | Detail | Recommended action |\n| --- | --- | --- | --- | --- | --- | --- |")
        for f in items:
            L.append(
                f"| {f.finding_id} | {f.system} | `{_esc(f.account)}` | {f.severity} | {_esc(f.hr_status)} / {_esc(f.hr_role)} | {_esc(f.detail)} | {_esc(f.recommendation)} |"
            )
    L.append("\n## How these were determined\n")
    L.append("- **Terminated user still has access:** the account matches an HR record with status `terminated` and the account is enabled (AC-2(3): disable accounts no longer associated with a user). Accounts already disabled are reported as compliant in the sign-off packet.")
    L.append("- **Excess admin:** the account holds administrator rights on a system that `config/policy.json` does not list in `admin_on` for the person's HR role (AC-2 authorization and review).")
    L.append("- **Orphaned:** no HR record matches the account's email, username or alternate IDs, and the account is not a documented service account (AC-2 review; AC-2(3) disable accounts not associated with a user).")
    L.append("\nPer-system sign-off packets are in `signoff/`. Inputs and hashes are in `manifest.json`.\n")
    return "\n".join(L)


def _signoff_md(system: str, result: Result, mode: str, roster_label: str, fake: bool) -> str:
    rows = result.inventory[system]
    finds = [f for f in result.findings if f.system == system]
    title = SYSTEM_TITLES.get(system, system)
    L = [f"# Access Review Sign-off Packet: {title}\n", _banner(fake)]
    L.append(f"**System:** {title} (`{system}`)  \n**As-of date:** {result.as_of.isoformat()}  \n**Data source mode:** {mode}  \n**HR roster:** `{roster_label}`  \n**Control:** NIST SP 800-53 Rev. 5 AC-2, AC-2(3)\n")
    L.append(f"\n## 1. Summary\n\n- Accounts reviewed: **{len(rows)}**\n- Exceptions: **{len(finds)}**\n- Accounts with no exception: **{sum(1 for r in rows if r.disposition != 'EXCEPTION')}**\n")
    L.append("\n## 2. Exceptions requiring a disposition\n")
    if finds:
        L.append("| ID | Account | Type | Severity | Detail | Disposition (circle one) | Ticket / date |\n| --- | --- | --- | --- | --- | --- | --- |")
        for f in finds:
            L.append(
                f"| {f.finding_id} | `{_esc(f.account)}` | {TYPE_TITLES[f.finding_type]} | {f.severity} | {_esc(f.detail)} | Disabled / Removed / Access justified / Risk accepted | |"
            )
    else:
        L.append("None.")
    L.append("\n## 3. Full account inventory\n")
    L.append("| Account | Type | Enabled | Admin | HR employee / status / role | Result |\n| --- | --- | --- | --- | --- | --- |")
    for r in rows:
        a = r.account
        hr = f"{r.hr.employee_id} / {r.hr.status} / {r.hr.role}" if r.hr else "(no HR match)"
        res = r.disposition + (f" ({', '.join(r.finding_ids)})" if r.finding_ids else "")
        L.append(f"| `{_esc(a.username)}` | {a.account_type} | {'yes' if a.enabled else 'no'} | {'yes' if a.is_admin else 'no'} | {_esc(hr)} | {_esc(res)} |")
    L.append("\n## 4. Reviewer attestation\n")
    L.append("I reviewed the account list and exceptions above against the HR roster as of the date shown. Every exception has a recorded disposition.\n")
    L.append("| Role | Name | Signature | Date |\n| --- | --- | --- | --- |\n| System owner / reviewer | | | |\n| ISSO | | | |\n")
    return "\n".join(L)
