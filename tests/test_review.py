"""Tests run only against the fictional fixtures in data/ plus small in-memory fakes. No network, no AWS."""
import csv
import json
import re
from datetime import date
from pathlib import Path

import pytest

from access_review.analysis import analyze
from access_review.cli import main
from access_review.connectors import REGISTRY, ConnectorError
from access_review.connectors.aws_iam import AwsIamConnector
from access_review.connectors.github_org import GithubOrgConnector
from access_review.connectors.msgraph import MsGraphConnector
from access_review.connectors.okta import OktaConnector
from access_review.models import Account
from access_review.policy import load_policy
from access_review.roster import load_roster

ROOT = Path(__file__).resolve().parent.parent
AS_OF = date(2026, 12, 4)


@pytest.fixture(scope="module")
def policy():
    return load_policy(ROOT / "config/policy.json")


@pytest.fixture(scope="module")
def roster():
    return load_roster(ROOT / "data/hr_roster.fake.csv")


@pytest.fixture(scope="module")
def result(policy, roster):
    accounts = {s: c(policy).load_offline(ROOT / c.default_fixture) for s, c in REGISTRY.items()}
    return analyze(accounts, roster, policy, AS_OF)


def found(result):
    return {(f.system, f.account, f.finding_type, f.severity) for f in result.findings}


# ---- roster ---------------------------------------------------------------
def test_roster_loads_and_skips_banner(roster):
    assert len(roster) == 13
    assert sum(r.terminated for r in roster) == 4
    assert next(r for r in roster if r.employee_id == "FAKE-0003").termination_date == date(2026, 10, 15)


def test_roster_missing_columns(tmp_path):
    p = tmp_path / "r.csv"
    p.write_text("employee_id,full_name\n1,A\n")
    with pytest.raises(ValueError):
        load_roster(p)


# ---- connectors, offline --------------------------------------------------
def test_aws_admin_detection(policy):
    accts = {a.username: a for a in AwsIamConnector(policy).load_offline(ROOT / "data/fixtures/aws_iam.fake.json")}
    assert accts["jordan.lee"].is_admin  # via group Admins
    assert accts["elena.ortiz"].is_admin  # attached directly
    assert accts["temp.audit"].is_admin  # inline Action * / Resource *
    assert not accts["priya.shah"].is_admin
    assert not accts["marcus.webb"].is_admin  # PowerUserAccess is not admin
    assert not accts["svc-backup"].is_admin  # scoped inline policy


def test_github_admins_and_outside_collaborators(policy):
    accts = {a.username: a for a in GithubOrgConnector(policy).load_offline(ROOT / "data/fixtures/github_org.fake.json")}
    assert accts["ravi-iyer"].is_admin and not accts["sam-nguyen"].is_admin
    assert accts["chloe-baker"].account_type == "outside-collaborator"


def test_okta_status_and_read_only_admin(policy):
    accts = {a.username: a for a in OktaConnector(policy).load_offline(ROOT / "data/fixtures/okta_users.fake.json")}
    assert not accts["marcus.webb@example.com"].enabled  # DEPROVISIONED
    assert not accts["tyler.brooks@example.com"].enabled  # SUSPENDED
    assert accts["mia.park@example.com"].is_admin
    assert not accts["omar.haddad@example.com"].is_admin  # READ_ONLY_ADMIN is configured as non-admin


def test_msgraph_roles_and_disabled(policy):
    accts = {a.username: a for a in MsGraphConnector(policy).load_offline(ROOT / "data/fixtures/msgraph_users.fake.json")}
    assert accts["elena.ortiz@example.com"].is_admin
    assert not accts["omar.haddad@example.com"].is_admin  # Security Reader
    assert not accts["shared.old@example.com"].enabled


def test_generic_csv_offline_mode(policy, tmp_path):
    p = tmp_path / "gh.csv"
    p.write_text("# comment\nusername,email,enabled,is_admin,privileges\nsam-nguyen,,true,false,org-member\nravi-iyer,,true,true,org-owner;repo-admin\n")
    accts = GithubOrgConnector(policy).load_offline(p)
    assert [a.username for a in accts] == ["sam-nguyen", "ravi-iyer"]
    assert accts[1].is_admin and accts[1].privileges == ("org-owner", "repo-admin")


def test_missing_offline_file(policy):
    with pytest.raises(ConnectorError):
        AwsIamConnector(policy).load_offline("nope.json")


# ---- findings -------------------------------------------------------------
def test_expected_findings_exactly(result):
    assert found(result) == {
        ("aws", "marcus.webb", "TERMINATED_ACTIVE", "High"),
        ("aws", "elena.ortiz", "EXCESS_ADMIN", "Medium"),
        ("aws", "temp.audit", "ORPHANED", "High"),
        ("github", "chloe-baker", "TERMINATED_ACTIVE", "High"),
        ("github", "tyler-brooks", "TERMINATED_ACTIVE", "High"),
        ("github", "ravi-iyer", "EXCESS_ADMIN", "Medium"),
        ("github", "unknown-contrib-42", "ORPHANED", "Medium"),
        ("msgraph", "marcus.webb@example.com", "TERMINATED_ACTIVE", "High"),
        ("msgraph", "elena.ortiz@example.com", "EXCESS_ADMIN", "Medium"),
        ("msgraph", "shared.old@example.com", "ORPHANED", "Low"),
        ("okta", "sam.rivera@example.com", "TERMINATED_ACTIVE", "Low"),
        ("okta", "guest.vendor@vendor-fake.example", "ORPHANED", "Medium"),
    }


def test_disabled_terminated_users_are_not_flagged(result):
    okta = {r.account.username: r for r in result.inventory["okta"]}
    assert okta["marcus.webb@example.com"].disposition == "OK - terminated user, account disabled"
    assert okta["tyler.brooks@example.com"].finding_ids == []


def test_service_account_allowlist(result, policy):
    aws = {r.account.username: r for r in result.inventory["aws"]}
    assert aws["svc-backup"].disposition == "OK - documented service account"
    assert not any(f.account == "svc-backup" for f in result.findings)


def test_alt_id_matching(result):
    gh = {r.account.username: r for r in result.inventory["github"]}
    assert gh["pshah-dev"].hr.employee_id == "FAKE-0002"  # matched through alt_ids
    assert gh["jordan-lee"].hr.employee_id == "FAKE-0001"  # '-' vs '.' normalization


def test_allowed_admins_not_flagged(result):
    ok = {(f.system, f.account) for f in result.findings}
    assert ("aws", "jordan.lee") not in ok and ("github", "mia-park") not in ok
    assert ("okta", "dana.cole@example.com") not in ok  # hr-analyst may administer okta per policy


def test_terminated_admin_is_critical(policy, roster):
    acct = Account("aws", "marcus.webb", is_admin=True, privileges=("AdministratorAccess",), account_type="iam-user")
    r = analyze({"aws": [acct]}, roster, policy, AS_OF)
    assert [(f.finding_type, f.severity) for f in r.findings] == [("TERMINATED_ACTIVE", "Critical")]  # no duplicate EXCESS_ADMIN


def test_disable_window_boundary(policy, roster):
    acct = Account("okta", "sam.rivera@example.com")
    assert analyze({"okta": [acct]}, roster, policy, date(2026, 12, 5)).findings[0].severity == "Low"
    assert analyze({"okta": [acct]}, roster, policy, date(2026, 12, 6)).findings[0].severity == "High"


def test_controls_mapped(result):
    for f in result.findings:
        assert f.control.startswith(("AC-2(3)", "AC-2"))
        if f.finding_type == "TERMINATED_ACTIVE":
            assert "AC-2(3)" in f.control


def test_finding_ids_unique_and_stable(result):
    ids = [f.finding_id for f in result.findings]
    assert len(ids) == len(set(ids))
    assert "UAR-AWS-001" in ids


# ---- live connectors with mocked transports ------------------------------
class FakeResp:
    def __init__(self, body, status=200, links=None):
        self._b, self.status_code, self.links = body, status, links or {}

    def json(self):
        return self._b


class FakeSession:
    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def get(self, url, headers=None, params=None, timeout=None):
        self.calls.append((url, params))
        for key, resp in self.routes.items():
            if url.endswith(key):
                return resp(params) if callable(resp) else resp
        return FakeResp({}, 404)

    def post(self, url, data=None, timeout=None):
        self.calls.append((url, None))
        return FakeResp({"access_token": "tok"})


def test_github_live_paginates_and_is_read_only(policy):
    def members(params):
        if params["role"] == "admin":
            return FakeResp([{"login": "a-owner"}])
        full = [{"login": f"u{i}"} for i in range(100)] if params["page"] == 1 else [{"login": "a-owner"}]
        return FakeResp(full)

    s = FakeSession({"/orgs/o/members": members, "/orgs/o/outside_collaborators": FakeResp([{"login": "ext"}])})
    raw = GithubOrgConnector(policy).fetch_live(session=s, token="t", org="o")
    assert len(raw["members"]) == 101 and raw["admins"] == [{"login": "a-owner"}]
    accts = GithubOrgConnector(policy).parse(raw)
    assert any(a.username == "a-owner" and a.is_admin for a in accts)
    assert all(c[0].startswith("https://api.github.com/orgs/o/") for c in s.calls)


def test_github_live_needs_credentials(policy, monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.delenv("GITHUB_ORG", raising=False)
    with pytest.raises(ConnectorError):
        GithubOrgConnector(policy).fetch_live()


def test_github_live_http_error(policy):
    s = FakeSession({"/orgs/o/members": FakeResp({}, 403)})
    with pytest.raises(ConnectorError):
        GithubOrgConnector(policy).fetch_live(session=s, token="t", org="o")


def test_okta_live(policy):
    s = FakeSession({
        "/api/v1/users": FakeResp([{"id": "u1", "status": "ACTIVE", "profile": {"login": "x@example.com", "email": "x@example.com"}}]),
        "/api/v1/users/u1/roles": FakeResp([{"type": "SUPER_ADMIN"}]),
    })
    raw = OktaConnector(policy).fetch_live(session=s, org_url="https://dev-fake.okta.example", token="t")
    accts = OktaConnector(policy).parse(raw)
    assert accts[0].is_admin and accts[0].privileges == ("SUPER_ADMIN",)


def test_msgraph_live(policy):
    s = FakeSession({
        "/users": FakeResp({"value": [{"id": "g1", "userPrincipalName": "x@example.com", "accountEnabled": True}]}),
        "/directoryRoles": FakeResp({"value": [{"id": "r1", "displayName": "Global Administrator"}]}),
        "/directoryRoles/r1/members": FakeResp({"value": [{"id": "g1"}]}),
    })
    raw = MsGraphConnector(policy).fetch_live(session=s, tenant="t", client_id="c", client_secret="s")
    assert MsGraphConnector(policy).parse(raw)[0].is_admin


def test_aws_live_uses_only_the_read_api(policy):
    class Pager:
        def paginate(self, **kw):
            assert "Filter" in kw
            yield {"UserDetailList": [{"UserName": "p1", "GroupList": []}], "GroupDetailList": []}
            yield {"UserDetailList": [{"UserName": "p2", "GroupList": []}], "GroupDetailList": []}

    class Client:
        used = []

        def get_paginator(self, name):
            self.used.append(name)
            return Pager()

    c = Client()
    raw = AwsIamConnector(policy).fetch_live(client=c)
    assert c.used == ["get_account_authorization_details"]
    assert [u["UserName"] for u in raw["UserDetailList"]] == ["p1", "p2"]


# ---- CLI and outputs ------------------------------------------------------
def test_cli_requires_a_source(capsys):
    assert main([]) == 1


def test_cli_unknown_system(capsys):
    assert main(["--live", "nope"]) == 1


def test_cli_end_to_end_matches_committed_sample(tmp_path):
    out = tmp_path / "run"
    assert main(["--offline", "--as-of", "2026-12-04", "--out", str(out)]) == 0
    sample = ROOT / "sample_output"
    produced = sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())
    expected = sorted(p.relative_to(sample).as_posix() for p in sample.rglob("*") if p.is_file())
    assert produced == expected
    for rel in produced:
        assert (out / rel).read_text() == (sample / rel).read_text(), rel


def test_cli_fail_on_exceptions(tmp_path):
    assert main(["--offline", "--as-of", "2026-12-04", "--out", str(tmp_path), "--fail-on-exceptions"]) == 2


def test_signoff_packet_has_attestation_and_every_account(tmp_path):
    main(["--offline", "--as-of", "2026-12-04", "--out", str(tmp_path)])
    for system in REGISTRY:
        text = (tmp_path / "signoff" / f"{system}_signoff.md").read_text()
        assert "Reviewer attestation" in text and "FAKE SAMPLE DATA" in text


def test_exceptions_csv_columns(tmp_path):
    main(["--offline", "--as-of", "2026-12-04", "--out", str(tmp_path)])
    rows = list(csv.DictReader(open(tmp_path / "exceptions.csv")))
    assert len(rows) == 12 and {"finding_id", "control", "severity"} <= set(rows[0])


def test_snapshot_can_be_replayed(tmp_path):
    first = tmp_path / "a"
    main(["--offline", "--as-of", "2026-12-04", "--out", str(first)])
    second = tmp_path / "b"
    args = ["--as-of", "2026-12-04", "--out", str(second)]
    for s in REGISTRY:
        args += ["--from-file", f"{s}={first / 'evidence' / (s + '_accounts.json')}"]
    main(args)
    assert (first / "exceptions.csv").read_text() == (second / "exceptions.csv").read_text()


# ---- fake-data guard ------------------------------------------------------
def test_sample_data_is_clearly_fake():
    for r in load_roster(ROOT / "data/hr_roster.fake.csv"):
        assert r.employee_id.startswith("FAKE-") and r.email.endswith("example.com")
    for p in (ROOT / "data/fixtures").glob("*.json"):
        data = json.loads(p.read_text())
        assert "FAKE" in data["_note"]
        assert not re.search(r"\b\d{12}\b", p.read_text())  # no real-looking AWS account IDs
