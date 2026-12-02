"""Data stack: stateful resources that must outlive the compute stacks.

Kept separate so API/worker stacks can be destroyed and recreated freely (ADR 0013).
Prod: termination protection, RETAIN, point-in-time recovery.
"""

from __future__ import annotations

import aws_cdk as cdk
from aws_cdk import aws_dynamodb as dynamodb
from constructs import Construct


class DataStack(cdk.Stack):
    def __init__(self, scope: Construct, construct_id: str, *, stage: str, **kwargs) -> None:
        is_prod = stage == "prod"
        super().__init__(scope, construct_id, termination_protection=is_prod, **kwargs)

        # Created as a global table (TableV2) so a second-region replica is a one-line change
        # later (ADR 0005). Single-table design for runs, turns and approvals is ADR 0007.
        self.runs = dynamodb.TableV2(
            self,
            "Runs",
            partition_key=dynamodb.Attribute(name="run_id", type=dynamodb.AttributeType.STRING),
            billing=dynamodb.Billing.on_demand(),
            point_in_time_recovery_specification=dynamodb.PointInTimeRecoverySpecification(
                point_in_time_recovery_enabled=is_prod
            ),
            deletion_protection=is_prod,
            removal_policy=cdk.RemovalPolicy.RETAIN if is_prod else cdk.RemovalPolicy.DESTROY,
        )
        cdk.CfnOutput(self, "RunsTable", value=self.runs.table_name)
