#!/usr/bin/env bash
# Build, push and register the API image on AWS (ECR + ECS Fargate).
# All values come from environment variables; nothing account-specific is hard-coded.
#   export AWS_ACCOUNT_ID=123456789012 AWS_REGION=ap-south-1 ECR_REPOSITORY_PREFIX=purchase-intent
#   ./deploy/aws/deploy.sh
set -euo pipefail

: "${AWS_ACCOUNT_ID:?Set AWS_ACCOUNT_ID}"
: "${AWS_REGION:?Set AWS_REGION}"
ECR_REPOSITORY_PREFIX="${ECR_REPOSITORY_PREFIX:-purchase-intent}"
IMAGE_TAG="${IMAGE_TAG:-$(git rev-parse --short HEAD)}"
REGISTRY="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"
REPO="${ECR_REPOSITORY_PREFIX}-api"

aws ecr describe-repositories --repository-names "$REPO" --region "$AWS_REGION" >/dev/null 2>&1 \
  || aws ecr create-repository --repository-name "$REPO" --region "$AWS_REGION" >/dev/null

aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$REGISTRY"
docker build -f docker/Dockerfile.api -t "${REGISTRY}/${REPO}:${IMAGE_TAG}" .
docker push "${REGISTRY}/${REPO}:${IMAGE_TAG}"

export AWS_ACCOUNT_ID AWS_REGION ECR_REPOSITORY_PREFIX IMAGE_TAG
envsubst < deploy/aws/ecs-task-definition.json > /tmp/task-definition.json
aws ecs register-task-definition --cli-input-json file:///tmp/task-definition.json --region "$AWS_REGION"
echo "Registered task definition for ${REGISTRY}/${REPO}:${IMAGE_TAG}."
echo "Create or update an ECS service (see docs/AWS_DEPLOYMENT.md) to run it behind a load balancer."
