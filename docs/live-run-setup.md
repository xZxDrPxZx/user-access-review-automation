# Live run setup (accounts you own only)

Use a lab account or tenant that you personally own. Do not point this at an employer's systems. Live runs write personal data to `output/` (git-ignored). Review it before you share anything, and never commit it.

1. Copy the fake roster and replace it with a roster for **your own lab**, including yourself and any test users you create:
   `cp data/hr_roster.fake.csv data/hr_roster.local.csv` (then edit; `data/*.local.*` is git-ignored). Add yourself, or the tool will list you as orphaned.
2. Run with only the systems you set up:
   ```bash
   python review.py --roster data/hr_roster.local.csv --live aws,github --as-of $(date +%F)
   ```

## AWS IAM (free tier)

Needs one read-only permission: `iam:GetAccountAuthorizationDetails`. Create a dedicated IAM user (or use SSO) with this policy and nothing else:

```json
{
  "Version": "2012-10-17",
  "Statement": [{"Effect": "Allow", "Action": "iam:GetAccountAuthorizationDetails", "Resource": "*"}]
}
```

Credentials come from the normal boto3 chain: `aws configure --profile access-review` and `export AWS_PROFILE=access-review`. IAM is free; the review makes no changes. To create test cases, add a few IAM users to your own account: one in a group with `AdministratorAccess`, one with no HR match.

## GitHub organization you own

Create a free organization. Create a **fine-grained personal access token** (or a classic token) with **organization members read** access:

- Classic token: scope `read:org`.
- Fine-grained token: resource owner = your org, Organization permission **Members: Read**.

```bash
export GITHUB_TOKEN=...      # never commit this
export GITHUB_ORG=your-org
```

Outside collaborators are listed with the same permission. Only owners see the full list of members and collaborators, so use an owner's token.

## Optional: Okta developer tenant

Free Okta Integrator/developer tenant. Create an API token under Security > API with a read-only admin (a custom admin role limited to viewing users and role assignments is best).

```bash
export OKTA_ORG_URL=https://dev-XXXXXXX.okta.com
export OKTA_API_TOKEN=...
```

## Optional: Microsoft 365 developer tenant (Microsoft Graph)

Register an app in your own tenant and grant **application** permissions `User.Read.All` and `RoleManagement.Read.Directory` (or `Directory.Read.All`), then grant admin consent.

```bash
export MSGRAPH_TENANT_ID=...
export MSGRAPH_CLIENT_ID=...
export MSGRAPH_CLIENT_SECRET=...     # short-lived secret; delete it after the run
```

## What to record after a live run

Keep the generated `output/review-<date>/manifest.json` (input hashes, counts) and the signed sign-off packets as your replayable evidence. Then replace the `[PENDING LIVE RUN]` placeholders in the README with what you actually saw (counts only; no real usernames).
