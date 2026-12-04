# Data

Everything in this folder is **fictional sample data** created for this project. "Example Co", its people, accounts, and system exports do not exist.

| File | What it is |
| --- | --- |
| `hr_roster.fake.csv` | Fake HR roster (13 people, 4 terminated, one of them terminated on the as-of date of the sample run). |
| `fixtures/aws_iam.fake.json` | Fake export in the shape of `aws iam get-account-authorization-details`. |
| `fixtures/github_org.fake.json` | Fake GitHub org member / owner / outside-collaborator lists. |
| `fixtures/okta_users.fake.json` | Fake Okta users and role assignments. |
| `fixtures/msgraph_users.fake.json` | Fake Microsoft Graph users and directory-role members. |

Real data goes in `data/*.local.*` and `output/`, both git-ignored. Never commit a real roster or a live export.
