# Access Review Sign-off Packet: AWS IAM

> **FAKE SAMPLE DATA.** Every person, account and finding below is fictional (generated from `data/*.fake.*`). Nothing here is from a real system.


**System:** AWS IAM (`aws`)  
**As-of date:** 2026-12-04  
**Data source mode:** offline  
**HR roster:** `data/hr_roster.fake.csv`  
**Control:** NIST SP 800-53 Rev. 5 AC-2, AC-2(3)


## 1. Summary

- Accounts reviewed: **8**
- Exceptions: **3**
- Accounts with no exception: **5**


## 2. Exceptions requiring a disposition

| ID | Account | Type | Severity | Detail | Disposition (circle one) | Ticket / date |
| --- | --- | --- | --- | --- | --- | --- |
| UAR-AWS-001 | `marcus.webb` | Terminated user still has access | High | HR shows user terminated 2026-10-15; account is still enabled (50 days after termination; window is 1 day(s)). | Disabled / Removed / Access justified / Risk accepted | |
| UAR-AWS-002 | `elena.ortiz` | Administrator rights exceed HR role entitlement | Medium | Administrator rights (AdministratorAccess) not permitted for HR role 'finance' on aws. | Disabled / Removed / Access justified / Risk accepted | |
| UAR-AWS-003 | `temp.audit` | Orphaned account (no HR match) | High | Enabled administrator account with no matching HR record (inline:temp-full-access). | Disabled / Removed / Access justified / Risk accepted | |

## 3. Full account inventory

| Account | Type | Enabled | Admin | HR employee / status / role | Result |
| --- | --- | --- | --- | --- | --- |
| `elena.ortiz` | iam-user | yes | yes | FAKE-0004 / active / finance | EXCEPTION (UAR-AWS-002) |
| `jordan.lee` | iam-user | yes | yes | FAKE-0001 / active / it-admin | OK |
| `marcus.webb` | iam-user | yes | no | FAKE-0003 / terminated / engineer | EXCEPTION (UAR-AWS-001) |
| `mia.park` | iam-user | yes | yes | FAKE-0008 / active / it-admin | OK |
| `omar.haddad` | iam-user | yes | no | FAKE-0009 / active / security-analyst | OK |
| `priya.shah` | iam-user | yes | no | FAKE-0002 / active / engineer | OK |
| `svc-backup` | iam-user | yes | no | (no HR match) | OK - documented service account |
| `temp.audit` | iam-user | yes | yes | (no HR match) | EXCEPTION (UAR-AWS-003) |

## 4. Reviewer attestation

I reviewed the account list and exceptions above against the HR roster as of the date shown. Every exception has a recorded disposition.

| Role | Name | Signature | Date |
| --- | --- | --- | --- |
| System owner / reviewer | | | |
| ISSO | | | |
