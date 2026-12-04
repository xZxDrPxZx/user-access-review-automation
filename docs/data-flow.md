# Data flow

```
AWS IAM  --\
GitHub   ----\  connectors (live API or offline export)
Okta     ----/        |
M365     --/          v
                  analysis  <---- data/hr_roster.csv
                      ^     <---- config/policy.json (role entitlements, disable window, service accounts)
                      |
                      v
   exceptions_report.md   exceptions.csv   signoff/<system>_signoff.md
   evidence/<system>_accounts.json         manifest.json (inputs + SHA-256, counts, as-of date)
```

Replay: every output is a pure function of the roster, the policy, the system exports and `--as-of`. Re-run with the same inputs and the outputs are byte-identical; `tests/test_review.py` checks this against `sample_output/`.
