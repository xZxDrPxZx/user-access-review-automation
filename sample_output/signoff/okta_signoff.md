# Access Review Sign-off Packet: Okta

> **FAKE SAMPLE DATA.** Every person, account and finding below is fictional (generated from `data/*.fake.*`). Nothing here is from a real system.


**System:** Okta (`okta`)  
**As-of date:** 2026-12-04  
**Data source mode:** offline  
**HR roster:** `data/hr_roster.fake.csv`  
**Control:** NIST SP 800-53 Rev. 5 AC-2, AC-2(3)


## 1. Summary

- Accounts reviewed: **9**
- Exceptions: **2**
- Accounts with no exception: **7**


## 2. Exceptions requiring a disposition

| ID | Account | Type | Severity | Detail | Disposition (circle one) | Ticket / date |
| --- | --- | --- | --- | --- | --- | --- |
| UAR-OKTA-001 | `sam.rivera@example.com` | Terminated user still has access | Low | HR shows user terminated 2026-12-04; account still enabled but within the 1-day disable window (0 day(s) elapsed). | Disabled / Removed / Access justified / Risk accepted | |
| UAR-OKTA-002 | `guest.vendor@vendor-fake.example` | Orphaned account (no HR match) | Medium | Enabled account with no matching HR record and no documented service-account owner. | Disabled / Removed / Access justified / Risk accepted | |

## 3. Full account inventory

| Account | Type | Enabled | Admin | HR employee / status / role | Result |
| --- | --- | --- | --- | --- | --- |
| `dana.cole@example.com` | user | yes | yes | FAKE-0006 / active / hr-analyst | OK |
| `guest.vendor@vendor-fake.example` | user | yes | no | (no HR match) | EXCEPTION (UAR-OKTA-002) |
| `jordan.lee@example.com` | user | yes | yes | FAKE-0001 / active / it-admin | OK |
| `marcus.webb@example.com` | user | no | no | FAKE-0003 / terminated / engineer | OK - terminated user, account disabled |
| `mia.park@example.com` | user | yes | yes | FAKE-0008 / active / it-admin | OK |
| `omar.haddad@example.com` | user | yes | no | FAKE-0009 / active / security-analyst | OK |
| `priya.shah@example.com` | user | yes | no | FAKE-0002 / active / engineer | OK |
| `sam.rivera@example.com` | user | yes | no | FAKE-0013 / terminated / engineer | EXCEPTION (UAR-OKTA-001) |
| `tyler.brooks@example.com` | user | no | no | FAKE-0007 / terminated / engineer | OK - terminated user, account disabled |

## 4. Reviewer attestation

I reviewed the account list and exceptions above against the HR roster as of the date shown. Every exception has a recorded disposition.

| Role | Name | Signature | Date |
| --- | --- | --- | --- |
| System owner / reviewer | | | |
| ISSO | | | |
