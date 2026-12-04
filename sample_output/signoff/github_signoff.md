# Access Review Sign-off Packet: GitHub organization

> **FAKE SAMPLE DATA.** Every person, account and finding below is fictional (generated from `data/*.fake.*`). Nothing here is from a real system.


**System:** GitHub organization (`github`)  
**As-of date:** 2026-12-04  
**Data source mode:** offline  
**HR roster:** `data/hr_roster.fake.csv`  
**Control:** NIST SP 800-53 Rev. 5 AC-2, AC-2(3)


## 1. Summary

- Accounts reviewed: **8**
- Exceptions: **4**
- Accounts with no exception: **4**


## 2. Exceptions requiring a disposition

| ID | Account | Type | Severity | Detail | Disposition (circle one) | Ticket / date |
| --- | --- | --- | --- | --- | --- | --- |
| UAR-GITHUB-001 | `chloe-baker` | Terminated user still has access | High | HR shows user terminated 2026-11-30; account is still enabled (4 days after termination; window is 1 day(s)). | Disabled / Removed / Access justified / Risk accepted | |
| UAR-GITHUB-002 | `tyler-brooks` | Terminated user still has access | High | HR shows user terminated 2026-11-20; account is still enabled (14 days after termination; window is 1 day(s)). | Disabled / Removed / Access justified / Risk accepted | |
| UAR-GITHUB-003 | `ravi-iyer` | Administrator rights exceed HR role entitlement | Medium | Administrator rights (org-owner) not permitted for HR role 'engineer' on github. | Disabled / Removed / Access justified / Risk accepted | |
| UAR-GITHUB-004 | `unknown-contrib-42` | Orphaned account (no HR match) | Medium | Enabled account with no matching HR record and no documented service-account owner. | Disabled / Removed / Access justified / Risk accepted | |

## 3. Full account inventory

| Account | Type | Enabled | Admin | HR employee / status / role | Result |
| --- | --- | --- | --- | --- | --- |
| `chloe-baker` | outside-collaborator | yes | no | FAKE-0010 / terminated / contractor | EXCEPTION (UAR-GITHUB-001) |
| `jordan-lee` | user | yes | yes | FAKE-0001 / active / it-admin | OK |
| `mia-park` | user | yes | yes | FAKE-0008 / active / it-admin | OK |
| `pshah-dev` | user | yes | no | FAKE-0002 / active / engineer | OK |
| `ravi-iyer` | user | yes | yes | FAKE-0011 / active / engineer | EXCEPTION (UAR-GITHUB-003) |
| `sam-nguyen` | user | yes | no | FAKE-0005 / active / engineer | OK |
| `tyler-brooks` | user | yes | no | FAKE-0007 / terminated / engineer | EXCEPTION (UAR-GITHUB-002) |
| `unknown-contrib-42` | user | yes | no | (no HR match) | EXCEPTION (UAR-GITHUB-004) |

## 4. Reviewer attestation

I reviewed the account list and exceptions above against the HR roster as of the date shown. Every exception has a recorded disposition.

| Role | Name | Signature | Date |
| --- | --- | --- | --- |
| System owner / reviewer | | | |
| ISSO | | | |
