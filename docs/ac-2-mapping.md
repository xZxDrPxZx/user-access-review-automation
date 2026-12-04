# Mapping to NIST SP 800-53 Rev. 5: AC-2 and AC-2(3)

**AC-2 Account Management** requires an organization to manage system accounts: define account types, authorize access based on a valid authorization, and **review accounts for compliance with account management requirements** at an organization-defined frequency (the periodic access review). **AC-2(3) Disable Accounts** requires disabling accounts within an organization-defined time period when they are no longer associated with a user or individual (among other conditions such as expiration, policy violation and inactivity).

This tool automates the *evidence-gathering and comparison* half of that review. A person still has to make and sign each decision.

| Finding type | What the tool checks | Control | Why it maps |
| --- | --- | --- | --- |
| `TERMINATED_ACTIVE` | HR status is `terminated` and the account is still enabled on a system | **AC-2(3)** (primary), AC-2 | The account is no longer associated with a user and was not disabled within the defined period (`disable_within_days` in `config/policy.json`, a fictional default of 1 here; set your own policy value). Severity is Critical if the account is also an administrator, High once the window has passed, Low while still inside it. |
| `ORPHANED` | Account has no HR match and is not on the documented service-account allowlist | **AC-2** (review), **AC-2(3)** | The account is not associated with an identified individual. Either assign an owner (document it) or disable it. |
| `EXCESS_ADMIN` | Account is an administrator on a system that the person's HR role is not entitled to administer | **AC-2** (authorized access, account review) | Access must match a valid authorization; role entitlements are in `config/policy.json`. Related (not scored separately): AC-2(7) privileged user accounts and AC-6 least privilege. |

Terminated users whose accounts are already disabled (Okta `SUSPENDED` or `DEPROVISIONED`, Graph `accountEnabled: false`) are reported as compliant, which shows that the offboarding step worked.

## Limits (read before relying on it)

- AWS IAM has no "disabled" flag on a user, so an IAM user that still exists is treated as an access path. Deleting the user, or removing console access and access keys, is the fix.
- A user can be matched to HR only by email, username or the roster's `alt_ids` column. Anything else shows up as orphaned, which is the safe failure direction, but it needs a human to confirm.
- It does not look at last-login (inactivity is a separate AC-2(3) trigger), group membership inside applications, API tokens, or shared and break-glass accounts beyond the service-account allowlist.
- It is read-only. It never disables, deletes or changes anything.
