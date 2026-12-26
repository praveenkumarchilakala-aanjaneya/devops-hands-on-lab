# Day 19: Loki and Fluent Bit Installation & Troubleshooting

## 1. Overview

This document captures the installation, configuration, troubleshooting,
and validation performed during Day 19 of the DevOps hands-on lab.

### Environment

- GitHub Codespaces
- Kubernetes: Kind v1.37.0
- Helm: v4.3.1
- Loki Helm chart: 7.8.0
- Loki application: 3.6.21 (chart metadata)
- Fluent Bit Helm chart: 0.59.1
- Fluent Bit application: 5.2.2
- Grafana: Existing kube-prometheus-stack installation

### Architecture

FastAPI / Nginx
       |
       v
Kubernetes container stdout/stderr
       |
       v
Fluent Bit DaemonSet
       |
       v
Loki (SingleBinary)
       |
       v
Grafana Explore

### Kubernetes namespaces

- devops-lab: FastAPI and Nginx
- monitoring: Prometheus, Grafana, Alertmanager
- logging: Loki and Fluent Bit

---

## 2. Loki Installation

### Step 1: Add the Helm repository

```bash
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
```

Verify available versions:

```bash
helm search repo grafana/loki --versions | head -10
```

Selected chart version: 7.8.0.

### Step 2: Create the logging namespace

```bash
kubectl create namespace logging
```

Verify:

```bash
kubectl get namespace logging
```

### Step 3: Prepare Loki configuration

Configuration file:

`logging/loki-values.yaml`

Important settings:

- SingleBinary deployment
- One Loki replica
- Filesystem storage
- Replication factor: 1
- 2Gi persistent storage
- StorageClass: standard
- Loki Canary disabled
- Helm test disabled
- Gateway and caches disabled

The configuration is intended for a local learning environment.

### Step 4: Validate Helm configuration

```bash
helm pull grafana/loki \
  --version 7.8.0 \
  --untar \
  --untardir /tmp
```

Run lint:

```bash
helm lint /tmp/loki \
  -f logging/loki-values.yaml
```

Render Kubernetes manifests:

```bash
helm template loki /tmp/loki \
  --namespace logging \
  -f logging/loki-values.yaml \
  > /tmp/day19-loki-rendered.yaml
```

### Step 5: Install Loki

```bash
helm upgrade --install loki grafana/loki \
  --version 7.8.0 \
  --namespace logging \
  -f logging/loki-values.yaml \
  --timeout 5m
```

---

## 3. Troubleshooting Issue 1: Loki Canary Validation

### Error

```text
Helm test requires the Loki Canary to be enabled
```

### Root cause

The configuration disabled Loki Canary while the chart's
Helm test remained enabled.

### Resolution

Added the following configuration:

```yaml
lokiCanary:
  enabled: false

test:
  enabled: false
```

### Validation

```bash
helm template loki /tmp/loki \
  --namespace logging \
  -f logging/loki-values.yaml
```

Result: Helm templates rendered successfully.

### Lesson learned

Helm charts may contain validation rules that require
related configuration options to be changed together.

---

## 4. Troubleshooting Issue 2: Unsupported Helm Lint Flag

### Error

```text
Error: unknown flag: --version
```

### Root cause

The command attempted to pass `--version` directly
to `helm lint`.

### Resolution

Downloaded the pinned chart version:

```bash
helm pull grafana/loki \
  --version 7.8.0 \
  --untar \
  --untardir /tmp
```

Then ran:

```bash
helm lint /tmp/loki \
  -f logging/loki-values.yaml
```

### Result

```text
1 chart(s) linted, 0 chart(s) failed
```

### Lesson learned

Validate the exact chart version used for deployment.

---

## 5. Troubleshooting Issue 3: Loki PVC Pending

### Symptoms

```text
loki-0   0/2   Pending
```

PVC:

```text
storage-loki-0   Pending
```

### Kubernetes event

```text
storageclass.storage.k8s.io "local-path" not found
```

### Root cause

The configured StorageClass was `local-path`.

However, the actual StorageClass name was `standard`.

The provisioner was `rancher.io/local-path`.

### Diagnosis

```bash
kubectl get storageclass
```

Actual output:

```text
standard (default)   rancher.io/local-path
```

### Resolution

Updated `logging/loki-values.yaml`:

```yaml
singleBinary:
  persistence:
    enabled: true
    storageClass: standard
    size: 2Gi
```

### Lesson learned

A StorageClass name and its underlying provisioner
are different Kubernetes configuration properties.

---

## 6. Troubleshooting Issue 4: Immutable StatefulSet

### Error

```text
StatefulSet.apps "loki" is invalid:
spec.volumeClaimTemplates: field is immutable
```

### Root cause

The StatefulSet was originally created with the
incorrect StorageClass.

Changing the Helm values did not update the existing
StatefulSet volumeClaimTemplates.

### Diagnosis

```bash
kubectl get statefulset loki -n logging \
  -o jsonpath='{.spec.volumeClaimTemplates[0].spec.storageClassName}'
```

### Resolution

Because this was a new lab installation and the PVC
had never bound, the StatefulSet could be recreated.

Scaled down Loki:

```bash
kubectl scale statefulset loki \
  --replicas=0 \
  -n logging
```

Verified that the old PVC was absent:

```bash
kubectl get pvc -n logging
```

Deleted the old StatefulSet:

```bash
kubectl delete statefulset loki -n logging
```

Recreated it using Helm:

```bash
helm upgrade --install loki grafana/loki \
  --version 7.8.0 \
  --namespace logging \
  -f logging/loki-values.yaml
```

### Verification

```bash
kubectl get statefulset -n logging
kubectl get pvc -n logging
kubectl get pods -n logging
```

Result:

```text
loki-0           2/2 Running
storage-loki-0   Bound
```

The corrected StorageClass was `standard`.

### Important warning

This procedure was appropriate because the PVC was
unbound and no Loki data had been stored.

Do not delete StatefulSets or PVCs containing
production data without evaluating retention,
backup, recovery, and availability requirements.

---

## 7. Troubleshooting Issue 5: Loki Memberlist DNS Warnings

### Warning

```text
Failed to resolve loki-memberlist.logging.svc.cluster.local
```

### Investigation

Checked the services:

```bash
kubectl get svc -n logging
```

Confirmed that the memberlist service existed.

Checked Loki logs:

```bash
kubectl logs -n logging loki-0 -c loki --tail=50
```

### Resolution

No configuration change was required.

The logs subsequently showed:

```text
joining memberlist cluster succeeded
```

### Verification

```bash
kubectl get pods -n logging
```

Result:

```text
loki-0   2/2 Running
```

### Lesson learned

Startup warnings should be evaluated alongside
subsequent logs and readiness status before
making configuration changes.

---

## 8. Fluent Bit Installation

### Step 1: Add Helm repository

```bash
helm repo add fluent https://fluent.github.io/helm-charts
helm repo update
```

### Step 2: Prepare configuration

Configuration file:

`logging/fluent-bit-values.yaml`

Important settings:

- DaemonSet deployment
- Kubernetes container log collection
- Kubernetes metadata enrichment
- Loki output plugin
- Loki service port 3100
- CPU and memory resource limits

### Step 3: Validate configuration

```bash
helm pull fluent/fluent-bit \
  --version 0.59.1 \
  --untar \
  --untardir /tmp
```

```bash
helm lint /tmp/fluent-bit \
  -f logging/fluent-bit-values.yaml
```

### Step 4: Install Fluent Bit

```bash
helm upgrade --install fluent-bit fluent/fluent-bit \
  --version 0.59.1 \
  --namespace logging \
  -f logging/fluent-bit-values.yaml
```

### Step 5: Verify

```bash
kubectl get daemonset -n logging
kubectl get pods -n logging
```

Expected:

```text
fluent-bit   1/1 Running
```

---

## 9. Troubleshooting Issue 6: Port-Forward Connection Failure

### Error

```text
curl: (7) Failed to connect to localhost port 3100
```

### Root cause

The terminal running the original Loki port-forward
had been closed.

The port-forward process was no longer available.

### Resolution

Started a new port-forward:

```bash
kubectl port-forward -n logging svc/loki 3101:3100
```

Used the new local port:

```bash
curl -i http://localhost:3101/ready
```

### Result

```text
HTTP/1.1 200 OK

ready
```

### Additional error

```text
bind: address already in use
```

This occurred when another port-forward attempted
to use an already occupied local port.

### Lesson learned

The local port must match the active port-forward.

Closing the port-forward terminal does not stop Loki.

---

## 10. Troubleshooting Issue 7: LogQL JSON Parsing Error

### Error

```text
Expecting value: line 1 column 1 (char 0)
```

### Root cause

The curl request targeted localhost port 3100
after the original port-forward had stopped.

Python attempted to parse an empty response.

### Resolution

Used the active local port 3101.

### Verification

```bash
curl -sS -G \
  http://localhost:3101/loki/api/v1/query_range \
  --data-urlencode 'query={job="fluent-bit",kubernetes_namespace_name="devops-lab",kubernetes_container_name="fastapi"} |= "/health"' \
  --data-urlencode 'since=1h' \
  --data-urlencode 'limit=20' \
  | python -m json.tool
```

### Result

The Loki API returned:

```text
status: success
resultType: streams
totalEntriesReturned: 20
```

Both FastAPI replicas appeared in the results.

### Lesson learned

Verify HTTP connectivity and status before
attempting to parse API responses.

---

## 11. Grafana Integration

Reused the existing Grafana deployment.

Loki data source URL:

```text
http://loki.logging.svc.cluster.local:3100
```

### FastAPI logs

```logql
{job="fluent-bit",kubernetes_namespace_name="devops-lab",kubernetes_container_name="fastapi"}
```

### Nginx logs

```logql
{job="fluent-bit",kubernetes_namespace_name="devops-lab",kubernetes_container_name="nginx"}
```

### FastAPI health checks

```logql
{job="fluent-bit",kubernetes_namespace_name="devops-lab",kubernetes_container_name="fastapi"} |= "/health"
```

### Nginx errors

```logql
{job="fluent-bit",kubernetes_namespace_name="devops-lab",kubernetes_container_name="nginx"} |~ "error|ERROR|crit|emerg"
```

### HTTP 404 logs

```logql
{job="fluent-bit",kubernetes_namespace_name="devops-lab",kubernetes_container_name="nginx"} |= "404"
```

The Nginx error and 404 queries each returned one
matching entry during the observed time range.

The underlying error message was not investigated
further, so no application root cause was established.

---

## 12. Final Validation

### Kubernetes workloads

```bash
kubectl get pods -n logging
```

Observed:

```text
fluent-bit-fhjcs   1/1 Running
loki-0             2/2 Running
```

### Persistent storage

```bash
kubectl get pvc -n logging
```

Observed:

```text
storage-loki-0   Bound   2Gi   standard
```

### Resource consumption

```bash
kubectl top pods -n logging
```

Observed:

| Component | CPU | Memory |
|-----------|-----|--------|
| Fluent Bit | 3m | 13Mi |
| Loki | 7m | 144Mi |

### Existing monitoring stack

Prometheus, Grafana, and Alertmanager
remained operational.

---

## 13. Key Lessons Learned

1. Always inspect the actual Kubernetes StorageClass.
2. Helm lint and template validation do not guarantee
   successful Kubernetes scheduling.
3. StatefulSet volumeClaimTemplates are immutable.
4. Diagnose PVC failures using Kubernetes events.
5. Check pod readiness and logs together.
6. Fluent Bit log discovery does not independently
   prove successful Loki ingestion.
7. Verify log ingestion using Loki API queries.
8. Port-forwarding is temporary and local.
9. Use LogQL to filter logs by Kubernetes metadata.
10. Document actual errors and recovery evidence.

## 14. Scope

This implementation is intended for a local Kind
learning environment.

Production deployments require additional consideration
for availability, authentication, access controls,
durable storage, retention, resource sizing,
and operational recovery.
