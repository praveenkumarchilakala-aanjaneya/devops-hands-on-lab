# Day 19: Kubernetes Centralized Logging

## Objective

Implement centralized Kubernetes logging using Fluent Bit,
Grafana Loki, and Grafana.

## Environment

- GitHub Codespaces
- Kind Kubernetes cluster
- Kubernetes v1.37.0
- Helm
- FastAPI application
- Nginx application

## Architecture

FastAPI / Nginx
    |
    v
Kubernetes Container Logs
    |
    v
Fluent Bit DaemonSet
    |
    v
Grafana Loki
    |
    v
Grafana Explore

## Components

### Fluent Bit

- Deployed as a Kubernetes DaemonSet
- Collects container stdout/stderr logs
- Enriches logs with Kubernetes metadata
- Forwards logs to Loki

### Loki

- SingleBinary deployment
- One replica
- PersistentVolumeClaim: 2Gi
- StorageClass: standard
- Namespace: logging

### Grafana

- Reuses the existing monitoring Grafana instance
- Loki configured as a data source
- Supports LogQL queries

## Deployment

Install Loki:

helm upgrade --install loki grafana/loki \
  --version 7.8.0 \
  --namespace logging \
  -f logging/loki-values.yaml

Install Fluent Bit:

helm upgrade --install fluent-bit fluent/fluent-bit \
  --version 0.59.1 \
  --namespace logging \
  -f logging/fluent-bit-values.yaml

## Validation

kubectl get pods -n logging

kubectl get pvc -n logging

kubectl get daemonset -n logging

helm list -n logging

## LogQL Queries

FastAPI logs:

{job="fluent-bit",kubernetes_namespace_name="devops-lab",kubernetes_container_name="fastapi"}

Nginx logs:

{job="fluent-bit",kubernetes_namespace_name="devops-lab",kubernetes_container_name="nginx"}

FastAPI health checks:

{job="fluent-bit",kubernetes_namespace_name="devops-lab",kubernetes_container_name="fastapi"} |= "/health"

## Results

- Loki successfully deployed
- Persistent storage provisioned
- Fluent Bit collecting Kubernetes container logs
- FastAPI logs verified through Loki and Grafana
- Nginx logs verified through Grafana
- Existing monitoring stack remains operational

## Notes

This configuration is intended for a local Kind learning lab,
not a production high-availability environment.

## Installation and Troubleshooting

For detailed installation instructions, actual errors,
root-cause analysis, fixes, and validation evidence, see:

TROUBLESHOOTING.md
