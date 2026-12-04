# Access Review Exceptions Report

> **FAKE SAMPLE DATA.** Every person, account and finding below is fictional (generated from `data/*.fake.*`). Nothing here is from a real system.


**As-of date:** 2026-12-04  
**HR roster:** `data/hr_roster.fake.csv`  

**Control mapping:** NIST SP 800-53 Rev. 5 **AC-2** (Account Management, including the account review) and **AC-2(3)** (Disable Accounts)


## Scope and result

| System | Mode | Accounts reviewed | Exceptions |
| --- | --- | --- | --- |
| AWS IAM | offline | 8 | 3 |
| GitHub organization | offline | 8 | 4 |
| Microsoft 365 / Entra ID (Graph) | offline | 7 | 3 |
| Okta | offline | 9 | 2 |
| **Total** | | **32** | **12** |

**By type:** Terminated user still has access: 5, Administrator rights exceed HR role entitlement: 3, Orphaned account (no HR match): 4  
**By severity:** High: 5, Medium: 5, Low: 2


## Terminated user still has access (AC-2(3))

| ID | System | Account | Severity | HR status / role | Detail | Recommended action |
| --- | --- | --- | --- | --- | --- | --- |
| UAR-AWS-001 | aws | `marcus.webb` | High | terminated / engineer | HR shows user terminated 2026-10-15; account is still enabled (50 days after termination; window is 1 day(s)). | Disable the account now, review activity since the termination date, then remove it per the offboarding SOP. |
| UAR-GITHUB-001 | github | `chloe-baker` | High | terminated / contractor | HR shows user terminated 2026-11-30; account is still enabled (4 days after termination; window is 1 day(s)). | Disable the account now, review activity since the termination date, then remove it per the offboarding SOP. |
| UAR-GITHUB-002 | github | `tyler-brooks` | High | terminated / engineer | HR shows user terminated 2026-11-20; account is still enabled (14 days after termination; window is 1 day(s)). | Disable the account now, review activity since the termination date, then remove it per the offboarding SOP. |
| UAR-MSGRAPH-001 | msgraph | `marcus.webb@example.com` | High | terminated / engineer | HR shows user terminated 2026-10-15; account is still enabled (50 days after termination; window is 1 day(s)). | Disable the account now, review activity since the termination date, then remove it per the offboarding SOP. |
| UAR-OKTA-001 | okta | `sam.rivera@example.com` | Low | terminated / engineer | HR shows user terminated 2026-12-04; account still enabled but within the 1-day disable window (0 day(s) elapsed). | Disable before the window closes and keep the ticket as evidence. |

## Administrator rights exceed HR role entitlement (AC-2)

| ID | System | Account | Severity | HR status / role | Detail | Recommended action |
| --- | --- | --- | --- | --- | --- | --- |
| UAR-AWS-002 | aws | `elena.ortiz` | Medium | active / finance | Administrator rights (AdministratorAccess) not permitted for HR role 'finance' on aws. | Remove the administrator rights or document an approved exception (role change, break-glass, time-boxed elevation). |
| UAR-GITHUB-003 | github | `ravi-iyer` | Medium | active / engineer | Administrator rights (org-owner) not permitted for HR role 'engineer' on github. | Remove the administrator rights or document an approved exception (role change, break-glass, time-boxed elevation). |
| UAR-MSGRAPH-002 | msgraph | `elena.ortiz@example.com` | Medium | active / finance | Administrator rights (Global Administrator) not permitted for HR role 'finance' on msgraph. | Remove the administrator rights or document an approved exception (role change, break-glass, time-boxed elevation). |

## Orphaned account (no HR match) (AC-2)

| ID | System | Account | Severity | HR status / role | Detail | Recommended action |
| --- | --- | --- | --- | --- | --- | --- |
| UAR-AWS-003 | aws | `temp.audit` | High | (none) / (none) | Enabled administrator account with no matching HR record (inline:temp-full-access). | Identify an owner or disable the account (AC-2(3): no longer associated with a user); document the decision. |
| UAR-GITHUB-004 | github | `unknown-contrib-42` | Medium | (none) / (none) | Enabled account with no matching HR record and no documented service-account owner. | Identify an owner or disable the account (AC-2(3)); if it is a service account, add it to the policy allowlist with an owner. |
| UAR-MSGRAPH-003 | msgraph | `shared.old@example.com` | Low | (none) / (none) | Disabled account with no matching HR record. | Confirm the account is no longer needed and remove it. |
| UAR-OKTA-002 | okta | `guest.vendor@vendor-fake.example` | Medium | (none) / (none) | Enabled account with no matching HR record and no documented service-account owner. | Identify an owner or disable the account (AC-2(3)); if it is a service account, add it to the policy allowlist with an owner. |

## How these were determined

- **Terminated user still has access:** the account matches an HR record with status `terminated` and the account is enabled (AC-2(3): disable accounts no longer associated with a user). Accounts already disabled are reported as compliant in the sign-off packet.
- **Excess admin:** the account holds administrator rights on a system that `config/policy.json` does not list in `admin_on` for the person's HR role (AC-2 authorization and review).
- **Orphaned:** no HR record matches the account's email, username or alternate IDs, and the account is not a documented service account (AC-2 review; AC-2(3) disable accounts not associated with a user).

Per-system sign-off packets are in `signoff/`. Inputs and hashes are in `manifest.json`.
