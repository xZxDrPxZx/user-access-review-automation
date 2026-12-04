# Access Review Sign-off Packet: Microsoft 365 / Entra ID (Graph)

> **FAKE SAMPLE DATA.** Every person, account and finding below is fictional (generated from `data/*.fake.*`). Nothing here is from a real system.


**System:** Microsoft 365 / Entra ID (Graph) (`msgraph`)  
**As-of date:** 2026-12-04  
**Data source mode:** offline  
**HR roster:** `data/hr_roster.fake.csv`  
**Control:** NIST SP 800-53 Rev. 5 AC-2, AC-2(3)


## 1. Summary

- Accounts reviewed: **7**
- Exceptions: **3**
- Accounts with no exception: **4**


## 2. Exceptions requiring a disposition

| ID | Account | Type | Severity | Detail | Disposition (circle one) | Ticket / date |
| --- | --- | --- | --- | --- | --- | --- |
| UAR-MSGRAPH-001 | `marcus.webb@example.com` | Terminated user still has access | High | HR shows user terminated 2026-10-15; account is still enabled (50 days after termination; window is 1 day(s)). | Disabled / Removed / Access justified / Risk accepted | |
| UAR-MSGRAPH-002 | `elena.ortiz@example.com` | Administrator rights exceed HR role entitlement | Medium | Administrator rights (Global Administrator) not permitted for HR role 'finance' on msgraph. | Disabled / Removed / Access justified / Risk accepted | |
| UAR-MSGRAPH-003 | `shared.old@example.com` | Orphaned account (no HR match) | Low | Disabled account with no matching HR record. | Disabled / Removed / Access justified / Risk accepted | |

## 3. Full account inventory

| Account | Type | Enabled | Admin | HR employee / status / role | Result |
| --- | --- | --- | --- | --- | --- |
| `elena.ortiz@example.com` | user | yes | yes | FAKE-0004 / active / finance | EXCEPTION (UAR-MSGRAPH-002) |
| `jordan.lee@example.com` | user | yes | yes | FAKE-0001 / active / it-admin | OK |
| `marcus.webb@example.com` | user | yes | no | FAKE-0003 / terminated / engineer | EXCEPTION (UAR-MSGRAPH-001) |
| `mia.park@example.com` | user | yes | yes | FAKE-0008 / active / it-admin | OK |
| `nora.kim@example.com` | user | yes | no | FAKE-0012 / active / finance | OK |
| `omar.haddad@example.com` | user | yes | no | FAKE-0009 / active / security-analyst | OK |
| `shared.old@example.com` | user | no | no | (no HR match) | EXCEPTION (UAR-MSGRAPH-003) |

## 4. Reviewer attestation

I reviewed the account list and exceptions above against the HR roster as of the date shown. Every exception has a recorded disposition.

| Role | Name | Signature | Date |
| --- | --- | --- | --- |
| System owner / reviewer | | | |
| ISSO | | | |
