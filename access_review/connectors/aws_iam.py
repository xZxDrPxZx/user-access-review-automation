from __future__ import annotations

from typing import List

from ..models import Account
from .base import Connector, ConnectorError


def _allows_everything(doc: dict) -> bool:
    stmts = doc.get("Statement", [])
    if isinstance(stmts, dict):
        stmts = [stmts]
    for s in stmts:
        if s.get("Effect") != "Allow":
            continue
        actions = s.get("Action", [])
        resources = s.get("Resource", [])
        actions = [actions] if isinstance(actions, str) else actions
        resources = [resources] if isinstance(resources, str) else resources
        if "*" in actions and "*" in resources:
            return True
    return False


class AwsIamConnector(Connector):
    """AWS IAM users. Offline input = the output of ``aws iam get-account-authorization-details``.

    Live mode uses boto3 and makes ONE read-only API call (iam:GetAccountAuthorizationDetails, paginated).
    A user is 'admin' when AdministratorAccess (or another ARN in policy.admin_policy_arns) is attached to the
    user or one of its groups, or an inline policy allows Action "*" on Resource "*".
    """

    name = "aws"
    default_fixture = "data/fixtures/aws_iam.fake.json"

    def parse(self, raw: dict) -> List[Account]:
        admin_arns = set(self.policy.admin_policy_arns)
        groups = {g["GroupName"]: g for g in raw.get("GroupDetailList", [])}
        accounts = []
        for u in raw.get("UserDetailList", []):
            privs, admin = [], False

            def add_attached(items):
                nonlocal admin
                for p in items or []:
                    privs.append(p["PolicyName"])
                    if p.get("PolicyArn") in admin_arns:
                        admin = True

            def add_inline(items):
                nonlocal admin
                for p in items or []:
                    privs.append(f"inline:{p['PolicyName']}")
                    if _allows_everything(p.get("PolicyDocument", {})):
                        admin = True

            add_attached(u.get("AttachedManagedPolicies"))
            add_inline(u.get("UserPolicyList"))
            for gname in u.get("GroupList", []):
                g = groups.get(gname, {})
                privs.append(f"group:{gname}")
                add_attached(g.get("AttachedManagedPolicies"))
                add_inline(g.get("GroupPolicyList"))
            tags = {t["Key"].lower(): t["Value"] for t in u.get("Tags", [])}
            accounts.append(
                Account(
                    system=self.name,
                    username=u["UserName"],
                    email=tags.get("email", ""),
                    display_name=tags.get("name", ""),
                    enabled=True,  # IAM users have no 'disabled' flag; existence == access path
                    is_admin=admin,
                    privileges=tuple(dict.fromkeys(privs)),
                    account_type="iam-user",
                )
            )
        return accounts

    def fetch_live(self, client=None) -> dict:
        if client is None:
            try:
                import boto3  # imported lazily so offline mode needs no AWS SDK
            except ImportError as exc:  # pragma: no cover
                raise ConnectorError("aws live mode needs boto3: pip install boto3") from exc
            client = boto3.client("iam")
        merged = {"UserDetailList": [], "GroupDetailList": []}
        paginator = client.get_paginator("get_account_authorization_details")
        for page in paginator.paginate(Filter=["User", "Group", "LocalManagedPolicy", "AWSManagedPolicy"]):
            merged["UserDetailList"] += page.get("UserDetailList", [])
            merged["GroupDetailList"] += page.get("GroupDetailList", [])
        return merged
