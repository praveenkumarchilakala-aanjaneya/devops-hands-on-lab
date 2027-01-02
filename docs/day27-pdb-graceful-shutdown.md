# Day 27: Kubernetes PodDisruptionBudget (PDB) and Graceful Shutdown

## 1. Objective

The objective of Day 27 is to understand how Kubernetes maintains application availability during voluntary disruptions and how graceful pod termination works.

### Learning Goals

- Deploy an application with multiple replicas.
- Configure a Kubernetes PodDisruptionBudget.
- Understand `minAvailable` and allowed disruptions.
- Test successful voluntary pod eviction.
- Test blocked pod eviction.
- Configure a `preStop` lifecycle hook.
- Understand SIGTERM and termination grace periods.
- Observe automatic pod replacement.
- Troubleshoot Kubernetes cluster recovery issues.

---

## 2. Lab Environment

| Component | Configuration |
|---|---|
| Development Environment | GitHub Codespaces |
| Container Runtime | Docker |
| Kubernetes Distribution | kind |
| Kubernetes Version | v1.37.0 |
| Cluster Name | devops-lab |
| Namespace | day27-availability |
| Application | NGINX |
| Deployment | availability-demo |
| Replicas | 3 |
| PDB | availability-demo-pdb |
| Minimum Available Pods | 2 |
| Termination Grace Period | 40 seconds |
| preStop Delay | 10 seconds |

### Repository Structure

```text
devops-hands-on-lab/
├── kubernetes/
│   └── day27-availability/
│       ├── namespace.yaml
│       ├── deployment.yaml
│       └── pdb.yaml
├── scripts/
│   └── restore-day27.sh
└── docs/
    └── day27-pdb-graceful-shutdown.md
```

---

## 3. Kubernetes Deployment

Created a Deployment with three NGINX replicas.

Configuration file:

`kubernetes/day27-availability/deployment.yaml`

### Important Configuration

```yaml
spec:
  replicas: 3
```

This ensures that Kubernetes maintains three desired replicas.

### Graceful Shutdown Configuration

```yaml
terminationGracePeriodSeconds: 40
```

The pod receives a 40-second termination grace period.

### preStop Lifecycle Hook

```yaml
lifecycle:
  preStop:
    exec:
      command:
        - /bin/sh
        - -c
        - "echo 'preStop hook started'; sleep 10"
```

The hook introduces a 10-second delay before the container receives its termination signal during normal pod termination.

### Readiness Probe

```yaml
readinessProbe:
  httpGet:
    path: /
    port: 80
  initialDelaySeconds: 2
  periodSeconds: 5
```

The readiness probe checks whether NGINX is ready to serve traffic.

### Deployment Verification

```bash
kubectl get deployment -n day27-availability
```

Observed result:

```text
NAME                READY   UP-TO-DATE   AVAILABLE
availability-demo   3/3     3            3
```

---

## 4. PodDisruptionBudget Configuration

Created:

`kubernetes/day27-availability/pdb.yaml`

Configuration:

```yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: availability-demo-pdb
  namespace: day27-availability
spec:
  minAvailable: 2
  selector:
    matchLabels:
      app: availability-demo
```

### Explanation

The PDB requires at least two healthy application replicas during voluntary evictions.

With three healthy replicas:

```text
Current Healthy Pods = 3
Minimum Available = 2
Allowed Disruptions = 1
```

Verification:

```bash
kubectl get pdb -n day27-availability
```

Observed:

```text
MIN AVAILABLE   ALLOWED DISRUPTIONS
2               1
```

---

## 5. Experiment 1: Successful Pod Eviction

### Objective

Verify that Kubernetes permits voluntary eviction when sufficient healthy replicas exist.

### Initial State

```text
Replicas: 3
Healthy Pods: 3
Minimum Available: 2
Allowed Disruptions: 1
```

### Select a Pod

```bash
POD=$(kubectl get pods \
  -n day27-availability \
  -l app=availability-demo \
  -o jsonpath='{.items[0].metadata.name}')
```

### Execute Eviction

```bash
kubectl create --raw \
  "/api/v1/namespaces/day27-availability/pods/${POD}/eviction" \
  -f - <<EOF
{
  "apiVersion": "policy/v1",
  "kind": "Eviction",
  "metadata": {
    "name": "${POD}",
    "namespace": "day27-availability"
  }
}
EOF
```

### 