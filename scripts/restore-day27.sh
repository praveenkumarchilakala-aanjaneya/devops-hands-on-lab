#!/usr/bin/env bash
set -euo pipefail

echo "Checking Docker..."
docker info >/dev/null

echo "Checking kind cluster..."
if ! kind get clusters | grep -qx devops-lab; then
    kind create cluster --name devops-lab
fi

echo "Checking Kubernetes API..."
kubectl --context kind-devops-lab get nodes

echo "Restoring Day 27 resources..."
kubectl --context kind-devops-lab apply \
    -f kubernetes/day27-availability/namespace.yaml

kubectl --context kind-devops-lab apply \
    -f kubernetes/day27-availability/deployment.yaml

kubectl --context kind-devops-lab apply \
    -f kubernetes/day27-availability/pdb.yaml

echo "Waiting for Deployment..."
kubectl --context kind-devops-lab rollout status \
    deployment/availability-demo \
    -n day27-availability \
    --timeout=120s

echo "Final status:"
kubectl --context kind-devops-lab get pods,pdb \
    -n day27-availability
