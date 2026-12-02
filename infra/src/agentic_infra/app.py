"""CDK entry point.  cd infra && cdk synth | cdk diff | cdk deploy

One stack per environment. The stage name comes from the `stage` context value:
    cdk deploy -c stage=prod
"""

from __future__ import annotations

import os

import aws_cdk as cdk
from cdk_nag import AwsSolutionsChecks

from agentic_infra.api_stack import ApiStack
from agentic_infra.data_stack import DataStack


def main() -> None:
    app = cdk.App()
    stage = app.node.try_get_context("stage") or "dev"
    env = cdk.Environment(
        account=os.environ.get("CDK_DEFAULT_ACCOUNT"),
        region=os.environ.get("CDK_DEFAULT_REGION", "us-east-1"),
    )
    data = DataStack(app, f"agentic-{stage}-data", stage=stage, env=env)
    ApiStack(app, f"agentic-{stage}-api", stage=stage, runs=data.runs, env=env)
    cdk.Tags.of(app).add("project", "agentic-platform")
    cdk.Tags.of(app).add("stage", stage)
    # cdk-nag (AWS Solutions rules) runs on every synth and fails it on findings. Accepted
    # exceptions are acknowledged next to the resource, each with a written reason.
    cdk.Validations.of(app).add_plugins(AwsSolutionsChecks(app, verbose=True))
    app.synth()


if __name__ == "__main__":
    main()
