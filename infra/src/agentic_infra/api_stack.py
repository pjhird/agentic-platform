"""API stack: the agent API on Lambda (container image) + a function URL.

Stateless: it reads the runs table from DataStack, so it can be destroyed and recreated.
"""

from __future__ import annotations

from pathlib import Path

import aws_cdk as cdk
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from constructs import Construct

REPO_ROOT = Path(__file__).resolve().parents[3]
DOCKER_EXCLUDES = [
    ".git",
    ".venv",
    "**/node_modules",
    "**/cdk.out",
    "**/__pycache__",
    "apps/web",
    "docs",
    "infra",
    ".github",
    ".claude",
]


class ApiStack(cdk.Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        stage: str,
        runs: dynamodb.ITableV2,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)
        self.stage = stage

        fn = lambda_.DockerImageFunction(
            self,
            "ApiFunction",
            code=lambda_.DockerImageCode.from_image_asset(
                str(REPO_ROOT), file="apps/api/Dockerfile", exclude=DOCKER_EXCLUDES
            ),
            architecture=lambda_.Architecture.X86_64,
            memory_size=1024,
            timeout=cdk.Duration.minutes(5),  # agent runs make several model calls
            environment={"RUNS_TABLE": runs.table_name, "AGENTIC_PROVIDER": "bedrock"},
            log_group=logs.LogGroup(
                self,
                "ApiLogs",
                retention=logs.RetentionDays.ONE_MONTH,
                removal_policy=cdk.RemovalPolicy.DESTROY,
            ),
        )
        runs.grant_read_write_data(fn)
        # Calling Claude on Amazon Bedrock. Narrow `resources` to specific model and
        # inference-profile ARNs once the models are chosen, and check the IAM actions the
        # Bedrock Messages API (Mantle) endpoint needs in the current Bedrock docs.
        fn.add_to_role_policy(
            iam.PolicyStatement(
                actions=["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
                resources=["*"],
            )
        )

        role = fn.role
        assert role is not None
        cdk.Validations.of(role).acknowledge(
            cdk.Acknowledgment(
                id="AwsSolutions::AwsSolutions-IAM4[Policy::arn:<AWS::Partition>:iam::aws:policy/"
                "service-role/AWSLambdaBasicExecutionRole]",
                reason="Standard Lambda logging permissions only (CloudWatch Logs).",
            )
        )
        cdk.Validations.of(role).acknowledge(
            cdk.Acknowledgment(
                id="AwsSolutions::AwsSolutions-IAM5[Resource::*]",
                reason="Bedrock invoke on any model until model ARNs are pinned "
                "(docs/roadmap.md, Phase 1).",
            )
        )

        # IAM-authenticated URL: callers must sign requests (SigV4). Put API Gateway + Cognito
        # in front before exposing it to browsers (docs/roadmap.md).
        url = fn.add_function_url(auth_type=lambda_.FunctionUrlAuthType.AWS_IAM)

        cdk.CfnOutput(self, "ApiUrl", value=url.url)
