from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from . import __version__
from .analysis import analyze
from .connectors import REGISTRY, ConnectorError
from .policy import load_policy
from .report import write_all
from .roster import load_roster

ROOT = Path(__file__).resolve().parent.parent


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="review.py",
        description="Compare system user lists to an HR roster; write an exceptions report and per-system sign-off packets (NIST 800-53 AC-2, AC-2(3)).",
    )
    p.add_argument("--roster", default="data/hr_roster.fake.csv", help="HR roster CSV (default: the fake sample roster)")
    p.add_argument("--policy", default="config/policy.json", help="role entitlements and parameters")
    p.add_argument("--out", default=None, help="output directory (default: output/review-<as-of>)")
    p.add_argument("--as-of", default=None, help="review date YYYY-MM-DD (default: today). Fix it to make runs replayable")
    p.add_argument("--offline", action="store_true", help="run every connector in offline mode against the default fake fixtures")
    p.add_argument("--live", metavar="SYSTEMS", default="", help="comma-separated systems to pull live (aws,github,okta,msgraph)")
    p.add_argument("--from-file", action="append", default=[], metavar="SYSTEM=PATH",
                   help="offline export for one system (JSON or CSV); repeatable")
    p.add_argument("--fail-on-exceptions", action="store_true", help="exit 2 when any exception is found (for CI)")
    p.add_argument("--version", action="version", version=__version__)
    return p


def _resolve(path: str) -> Path:
    p = Path(path)
    return p if p.is_absolute() or p.exists() else ROOT / p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        as_of = date.fromisoformat(args.as_of) if args.as_of else date.today()
    except ValueError:
        print("error: --as-of must be YYYY-MM-DD", file=sys.stderr)
        return 1

    plan = {}  # system -> (mode, source)
    for item in args.from_file:
        if "=" not in item:
            print(f"error: --from-file expects SYSTEM=PATH, got {item!r}", file=sys.stderr)
            return 1
        s, path = item.split("=", 1)
        plan[s] = ("offline", str(_resolve(path)))
    for s in [x.strip() for x in args.live.split(",") if x.strip()]:
        plan[s] = ("live", "live API")
    if args.offline:
        for s, cls in REGISTRY.items():
            plan.setdefault(s, ("offline", str(_resolve(cls.default_fixture))))
    unknown = set(plan) - set(REGISTRY)
    if unknown:
        print(f"error: unknown system(s): {sorted(unknown)}; choose from {sorted(REGISTRY)}", file=sys.stderr)
        return 1
    if not plan:
        print("error: choose at least one source: --offline, --live aws,github,..., or --from-file SYSTEM=PATH", file=sys.stderr)
        return 1

    roster_path, policy_path = _resolve(args.roster), _resolve(args.policy)
    try:
        policy = load_policy(policy_path)
        roster = load_roster(roster_path)
        accounts = {}
        for system in sorted(plan):
            mode, source = plan[system]
            conn = REGISTRY[system](policy)
            accounts[system] = conn.load_live() if mode == "live" else conn.load_offline(source)
            print(f"[{system}] {mode}: {len(accounts[system])} accounts")
    except (ConnectorError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    result = analyze(accounts, roster, policy, as_of)
    out_dir = Path(args.out) if args.out else Path("output") / f"review-{as_of.isoformat()}"
    roster_label = Path(args.roster).as_posix()
    fake = roster_path.name.endswith(".fake.csv") and all(m == "offline" for m, _ in plan.values())
    modes = {s: plan[s][0] for s in plan}
    manifest_sources = {s: plan[s][1] for s in plan}
    write_all(result, out_dir, modes, manifest_sources, roster_path, policy_path, roster_label, fake)
    print(f"{len(result.findings)} exception(s) across {sum(len(v) for v in result.inventory.values())} accounts")
    print(f"report: {out_dir / 'exceptions_report.md'}")
    print(f"sign-off packets: {out_dir / 'signoff'}/")
    return 2 if (args.fail_on_exceptions and result.findings) else 0
