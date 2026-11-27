# AWS deployment (ECR + ECS Fargate)

**Status: configuration and script are provided but have not been executed.** Nothing here needs an account until you run it.
Running these steps creates billable AWS resources.

## Prerequisites
AWS CLI v2 configured (`aws configure`), Docker, `envsubst`, and an ECS cluster with a VPC, two subnets and a security group
that allows inbound TCP 8000 from your load balancer.

## 1. Set parameters (nothing is hard-coded in the repo)
```bash
export AWS_ACCOUNT_ID=<your 12-digit account id>
export AWS_REGION=<region, e.g. ap-south-1>
export ECR_REPOSITORY_PREFIX=purchase-intent
```

## 2. Build, push and register the task definition
```bash
./deploy/aws/deploy.sh
```
It creates the ECR repository if needed, pushes `purchase-intent-api:<git sha>`, renders
`deploy/aws/ecs-task-definition.json` with `envsubst`, and registers it. The task uses the `ecsTaskExecutionRole` role
(create it once with AWS's managed policy `AmazonECSTaskExecutionRolePolicy` if your account lacks it).

## 3. Run it as a service
```bash
aws ecs create-service --cluster <cluster> --service-name purchase-intent-api \
  --task-definition purchase-intent --desired-count 1 --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[<subnet-a>,<subnet-b>],securityGroups=[<sg>],assignPublicIp=ENABLED}" \
  --region "$AWS_REGION"
```
Put an Application Load Balancer in front for production and point its health check at `/health`.

## Dashboard
Build and push `docker/Dockerfile.dashboard` the same way (repository `purchase-intent-dashboard`, port 8501,
health path `/_stcore/health`) and register a second task definition.

## Hardening before real use
Add HTTPS and authentication in front of the API, restrict security groups, set CloudWatch alarms on `/health`,
and apply the monitoring and privacy review listed in `docs/MODEL_CARD.md`.
