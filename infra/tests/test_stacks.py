import json
from pathlib import Path

import aws_cdk as cdk
import pytest
from aws_cdk.assertions import Match, Template
from cdk_nag import AwsSolutionsChecks

from agentic_infra.api_stack import ApiStack
from agentic_infra.data_stack import DataStack

# Same feature flags as `cdk synth`, so tests see what deploys will see.
CDK_CONTEXT = json.loads((Path(__file__).parents[1] / "cdk.json").read_text())["context"]


def build(stage: str = "dev", nag: bool = False) -> tuple[cdk.App, DataStack, ApiStack]:
    app = cdk.App(context=CDK_CONTEXT)
    data = DataStack(app, f"test-{stage}-data", stage=stage)
    api = ApiStack(app, f"test-{stage}-api", stage=stage, runs=data.runs)
    if nag:
        cdk.Validations.of(app).add_plugins(AwsSolutionsChecks(app))
    return app, data, api


def test_runs_table_is_on_demand_keyed_by_run_id():
    _, data, _ = build()
    Template.from_stack(data).has_resource_properties(
        "AWS::DynamoDB::GlobalTable",
        {
            "KeySchema": [{"AttributeName": "run_id", "KeyType": "HASH"}],
            "BillingMode": "PAY_PER_REQUEST",
        },
    )


def test_prod_data_is_protected():
    _, data, _ = build("prod")
    template = Template.from_stack(data)
    template.has_resource(
        "AWS::DynamoDB::GlobalTable",
        {
            "DeletionPolicy": "Retain",
            "Properties": Match.object_like(
                {
                    "Replicas": [
                        Match.object_like(
                            {
                                "DeletionProtectionEnabled": True,
                                "PointInTimeRecoverySpecification": {
                                    "PointInTimeRecoveryEnabled": True
                                },
                            }
                        )
                    ]
                }
            ),
        },
    )
    assert data.termination_protection is True


def test_dev_data_can_be_torn_down():
    _, data, _ = build("dev")
    Template.from_stack(data).has_resource(
        "AWS::DynamoDB::GlobalTable", {"DeletionPolicy": "Delete"}
    )
    assert data.termination_protection is False


def test_function_url_requires_iam_auth():
    _, _, api = build()
    Template.from_stack(api).has_resource_properties("AWS::Lambda::Url", {"AuthType": "AWS_IAM"})


def test_lambda_can_call_bedrock_and_use_the_runs_table():
    _, _, api = build()
    template = Template.from_stack(api)
    for statement in (
        {"Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"]},
        {"Action": Match.array_with(["dynamodb:PutItem", "dynamodb:UpdateItem"])},
    ):
        template.has_resource_properties(
            "AWS::IAM::Policy",
            {"PolicyDocument": {"Statement": Match.array_with([Match.object_like(statement)])}},
        )


@pytest.mark.parametrize("stage", ["dev", "prod"])
def test_cdk_nag_aws_solutions_rules_pass(stage):
    app, _, _ = build(stage, nag=True)
    app.synth()  # raises ValidationFailed if any unacknowledged finding remains
