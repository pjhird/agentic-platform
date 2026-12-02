# Runbook: deploying

Deploys run only from GitHub Actions (**Actions → Deploy → Run workflow**), using OIDC.

## One-time setup per AWS account

Run these from a machine where you are signed in to the target AWS account as an administrator.

1. **Bootstrap CDK** (creates the asset bucket, ECR repository and deploy roles):
   ```bash
   cdk bootstrap aws://<ACCOUNT_ID>/us-east-1
   ```
2. **GitHub OIDC provider** (skip if the account already has one):
   ```bash
   aws iam create-open-id-connect-provider \
     --url https://token.actions.githubusercontent.com \
     --client-id-list sts.amazonaws.com
   ```
3. **Deploy role** trusted only by this repository's `dev` and `prod` environments. Save as
   `trust.json`, replacing `<ACCOUNT_ID>`:
   ```json
   {
     "Version": "2012-10-17",
     "Statement": [{
       "Effect": "Allow",
       "Principal": {"Federated": "arn:aws:iam::<ACCOUNT_ID>:oidc-provider/token.actions.githubusercontent.com"},
       "Action": "sts:AssumeRoleWithWebIdentity",
       "Condition": {
         "StringEquals": {"token.actions.githubusercontent.com:aud": "sts.amazonaws.com"},
         "StringLike": {"token.actions.githubusercontent.com:sub": [
           "repo:pjhird/agentic-platform:environment:dev",
           "repo:pjhird/agentic-platform:environment:prod"
         ]}
       }
     }]
   }
   ```
   ```bash
   aws iam create-role --role-name agentic-platform-github-deploy \
     --assume-role-policy-document file://trust.json
   # Let it assume the CDK bootstrap roles (which hold the real deploy permissions):
   aws iam put-role-policy --role-name agentic-platform-github-deploy --policy-name assume-cdk-roles \
     --policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Action":"sts:AssumeRole","Resource":"arn:aws:iam::<ACCOUNT_ID>:role/cdk-*"}]}'
   ```
4. **GitHub settings** for `pjhird/agentic-platform`:
   - Create environments `dev` and `prod` (add required reviewers to `prod`).
   - Repository variables: `AWS_DEPLOY_ROLE_ARN` = the role's ARN, `AWS_REGION` = `us-east-1`.
5. **Bedrock model access**: in the Bedrock console for `us-east-1`, make sure the Claude models
   you use are enabled for the account.

## Deploy

Actions → **Deploy** → choose `dev` or `prod` → Run. This deploys `agentic-{stage}-data` (the runs
table; protected in prod) and `agentic-{stage}-api`, which print `RunsTable` and `ApiUrl`.

## Smoke test

```bash
# Function URL uses IAM auth; sign requests, e.g. with awscurl:
awscurl --service lambda --region us-east-1 -X POST "$API_URL/runs" \
  -H 'content-type: application/json' -d '{"prompt":"What is 2+2?"}'
```

## Roll back

Re-run Deploy from the previous good commit (Actions → Deploy → "Use workflow from" a tag/SHA).
