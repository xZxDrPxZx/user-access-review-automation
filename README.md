# User Access Review Automation (AC-2 / AC-2(3))

> **STATUS: BUILT AND TESTED ON FAKE DATA, LIVE RESULTS PENDING.** Everything under `data/` and `sample_output/` is fictional.
> Results from my own lab tenants are marked `[PENDING LIVE RUN]` until I run it. Nothing in this repo claims results that do not exist yet.

**Target Role:** DoD Information System Security Officer (ISSO) / GRC analyst
**Requirement Demonstrated:** NIST SP 800-53 Rev. 5 **AC-2** (Account Management, including the periodic account review) and **AC-2(3)** (Disable Accounts)
**Core Competencies Demonstrated:** periodic user access review, joiner-mover-leaver (offboarding) verification, privileged-access review against role entitlements, orphaned-account detection, reviewer sign-off evidence, and read-only automation against AWS IAM, GitHub, Okta and Microsoft Graph.

---

## The Hook

An account that outlives its owner, or an administrator right nobody can justify, is the access-control failure an ISSO is expected to catch in every account review, and doing it by comparing exports in a spreadsheet does not scale or leave evidence. This tool compares user lists from each system to an HR roster and writes an exceptions report and a sign-off packet per system, and every output is reproducible from the roster, a policy file, the system exports and a fixed review date, with input SHA-256 hashes in a manifest so a reviewer can replay the run. On the fictional sample data it flags 12 exceptions across 32 accounts in four systems (committed in `sample_output/`), and on my own lab tenants the result is **[PENDING LIVE RUN: counts only]**.

*Background: I have onboarded roughly 300 and offboarded roughly 75 employees in an IT role, and the question that always followed an offboarding was "how do we know the access is really gone everywhere?" This project is that check.*

---

## What I Built

One command (`python review.py`) that does four things:

1. **Pulls user lists** through four connectors. Each has a **live mode** (read-only API calls) and an **offline mode** that reads an exported JSON or CSV file, so the logic can be tested and replayed without credentials:

   | Connector | Live mode (read-only) | Offline input |
   | --- | --- | --- |
   | `aws` | boto3, one call: `iam:GetAccountAuthorizationDetails` | output of `aws iam get-account-authorization-details`, or CSV |
   | `github` | REST API: org members, owners (`role=admin`), outside collaborators | the three JSON responses, or CSV |
   | `okta` (optional) | `GET /api/v1/users` and each user's role assignments | JSON, or CSV |
   | `msgraph` (optional) | Microsoft Graph users and directory-role members | JSON, or CSV |

2. **Compares each account to `data/hr_roster.fake.csv`** (matching on email, username or an `alt_ids` column) and flags three exception types:
   - **Terminated user still has access** (HR says terminated, account still enabled), with Critical severity if the account is also an administrator and a configurable disable window (`config/policy.json`).
   - **Excess admin rights**: administrator on a system that the person's HR role is not entitled to administer (role entitlements are in `config/policy.json`).
   - **Orphaned account**: no HR match and not on the documented service-account allowlist.
3. **Maps every finding to NIST 800-53 AC-2 or AC-2(3)** (see the paragraph below and `docs/ac-2-mapping.md`).
4. **Writes the evidence**: `exceptions_report.md`, `exceptions.csv`, one **sign-off packet per system** (`signoff/<system>_signoff.md`, with an exception disposition table, the full account inventory and a signature block), normalized account snapshots, and `manifest.json` (as-of date, input hashes, counts).

Accounts that are already disabled for a terminated user are reported as compliant, which is the evidence that offboarding worked.

### Repository layout

```
review.py                    single entry point
access_review/               connectors/, analysis.py, report.py, policy.py, roster.py, cli.py
config/policy.json           role entitlements, disable window, service-account allowlist (fictional)
data/hr_roster.fake.csv      FAKE HR roster
data/fixtures/*.fake.json    FAKE exports for AWS IAM, GitHub, Okta, Microsoft Graph
sample_output/               generated from the fake data (the exceptions report and sign-off packets)
docs/                        ac-2-mapping.md, live-run-setup.md, data-flow.md
tests/                       31 pytest tests (no network, no cloud account needed)
```

### Sample output (fictional data, as-of 2026-12-04)

| ID | System | Account | Type | Severity |
| --- | --- | --- | --- | --- |
| UAR-AWS-001 | aws | `marcus.webb` | Terminated user still has access | High |
| UAR-AWS-002 | aws | `elena.ortiz` | Administrator rights exceed HR role | Medium |
| UAR-AWS-003 | aws | `temp.audit` | Orphaned admin account | High |
| UAR-GITHUB-003 | github | `ravi-iyer` | Administrator rights exceed HR role | Medium |
| UAR-OKTA-001 | okta | `sam.rivera@example.com` | Terminated today, still inside the 1-day disable window | Low |

Full output: [`sample_output/exceptions_report.md`](sample_output/exceptions_report.md), and a sign-off packet such as [`sample_output/signoff/aws_signoff.md`](sample_output/signoff/aws_signoff.md).

### Mapping to AC-2 and AC-2(3)

**AC-2** requires an organization to manage accounts, authorize access based on a valid authorization, and review accounts for compliance on a defined frequency. Each system sign-off packet is that review: every account is listed with the HR record it was matched to, and every exception needs a recorded disposition and a signature. **AC-2(3)** requires disabling accounts within an organization-defined period once they are no longer associated with a user. The terminated-user and orphaned-account checks test exactly that, using a configurable window (`disable_within_days`, a fictional default of 1 day here), and the excess-admin check tests that privileged access still matches the role the person holds today. The tool only reads and reports; a human disables the accounts and signs the packet.

### Live-run results (to be filled after I run it on my own tenants)

| Metric | AWS IAM | GitHub org |
| --- | --- | --- |
| Accounts reviewed | [PENDING LIVE RUN] | [PENDING LIVE RUN] |
| Terminated users with access | [PENDING LIVE RUN] | [PENDING LIVE RUN] |
| Excess admin | [PENDING LIVE RUN] | [PENDING LIVE RUN] |
| Orphaned accounts | [PENDING LIVE RUN] | [PENDING LIVE RUN] |

---

## How to Run It

**Offline demo (no accounts or credentials needed):**

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python review.py --offline --as-of 2026-12-04     # writes output/review-2026-12-04/
pytest -q                                         # 31 tests
```

The result is identical to `sample_output/` (a test checks this).

**Replay from your own exports** (any one system, JSON in the shapes under `data/fixtures/` or a CSV with `username,email,enabled,is_admin,privileges`):

```bash
python review.py --from-file github=my_github_export.json --from-file aws=my_iam_export.json
```

**Live run against systems you own** (read-only; setup, minimum permissions and environment variables are in [`docs/live-run-setup.md`](docs/live-run-setup.md)):

```bash
python review.py --roster data/hr_roster.local.csv --live aws,github
```

Useful flags: `--as-of YYYY-MM-DD` (fix the review date for replayability), `--out DIR`, `--policy FILE`, `--fail-on-exceptions` (exit code 2 for CI or scheduled runs). Only run it against accounts and tenants you own or are authorized to review.

---

## What I'd Do Differently in Production

- **Source the roster from the HR system of record** (an HRIS feed or the identity provider) instead of a CSV, and key every account on a stable employee ID rather than matching on email and username.
- **Run it on a schedule against all in-scope systems**, with `--fail-on-exceptions` feeding a ticket queue, so disablement is tracked to closure instead of found once a year.
- **Add the AC-2(3) inactivity trigger** (last sign-in) and cover API keys, tokens, shared and break-glass accounts, and application-level roles. Today it covers account existence, enabled state and administrator rights only.
- **Put role entitlements under change control** with the system owners, and require a time-boxed approval record for every accepted excess-admin exception.
- **Protect the evidence**: store packets and snapshots in a records system with access controls, since a live run contains personal data, and capture reviewer signatures in a workflow tool rather than on paper.
- **Use workload identity instead of long-lived keys** for the read-only credentials, and review that role itself as an account.
- **Feed accepted-risk and unresolved exceptions into the POA&M** and the system's continuous monitoring plan, and tie disablement to the offboarding automation so this tool verifies it rather than replacing it.

---

## What I Learned

- A review is only as good as the identity match. Usernames differ between systems (`jordan.lee`, `jordan-lee`, `pshah-dev`), so an explicit alternate-ID column and a loud "orphaned" result beat guessing.
- "Disabled" means something different on every platform: AWS IAM users have no disabled state, Okta distinguishes `SUSPENDED` from `DEPROVISIONED`, and Graph uses `accountEnabled`. Treating a deleted or disabled account as compliant evidence of offboarding, and a still-enabled one as an AC-2(3) exception, needs that per-system detail.
- The disable window is an organization-defined parameter, so it belongs in a policy file, with an in-window state, not hard-coded.
- Making outputs deterministic (fixed as-of date, sorted records, hashed inputs) is what turns a script's output into evidence a reviewer can replay.
- Mocking each connector's API in tests let me verify the read-only call pattern and pagination without touching a real tenant.

---

*All people, accounts and systems in `data/` and `sample_output/` are fictional. No employer or customer data is used anywhere in this repo.*
