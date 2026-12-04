from .aws_iam import AwsIamConnector
from .base import Connector, ConnectorError
from .github_org import GithubOrgConnector
from .msgraph import MsGraphConnector
from .okta import OktaConnector

REGISTRY = {c.name: c for c in (AwsIamConnector, GithubOrgConnector, OktaConnector, MsGraphConnector)}

__all__ = ["REGISTRY", "Connector", "ConnectorError"]
