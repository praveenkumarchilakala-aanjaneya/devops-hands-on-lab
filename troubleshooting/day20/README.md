# Day 20: Kubernetes Troubleshooting and Observability

## 1. Overview

## 2. Environment

## 3. Lab 1: Grafana Readiness Troubleshooting

## 4. Lab 2: CrashLoopBackOff

## 5. Lab 3: ImagePullBackOff

## 6. Lab 4: Pending Pod Scheduling

## 7. Lab 5: OOMKilled

## 8. Lab 6: Observability Correlation

## 9. Troubleshooting Commands

## 10. Root Cause Analysis Summary

## 11. Lessons Learned

## 12. Conclusion

## Lab 2: CrashLoopBackOff Troubleshooting

### Problem

A Kubernetes container repeatedly terminated and
entered CrashLoopBackOff.

### Symptoms

- Pod not ready
- Container restarting
- BackOff warning events
- Nonzero container exit code

### Investigation

Commands used:

- kubectl get pods
- kubectl describe pod
- kubectl logs
- kubectl logs --previous
- kubectl get events

### Root Cause

The container startup command deliberately exited
with status code 1.

### Resolution

Replaced the failing command with a successful
startup command and recreated the demonstration pod.

### Validation

- Pod reached Running state
- Container became Ready
- Restart count returned to zero for the new pod
- Application startup logs confirmed successful execution

### Key Learning

CrashLoopBackOff indicates repeated container failures
with increasing restart delays. The underlying cause
must be identified using container state, logs,
exit codes, and Kubernetes events.

## Lab 3: ImagePullBackOff Troubleshooting

### Objective

Investigate and resolve a Kubernetes container image
retrieval failure.

### Environment

- Kubernetes: kind v1.37.0
- Namespace: day20-troubleshooting
- Pod: imagepull-demo
- Container: nginx

### Problem

The Kubernetes pod could not start because its
container image reference was invalid.

### Symptoms

- Pod readiness: 0/1
- Container state: Waiting
- Initial reason: ErrImagePull
- Subsequent reason: ImagePullBackOff
- Container restart count: 0

### Investigation

Commands used:

```bash
kubectl get pods -n day20-troubleshooting

kubectl describe pod imagepull-demo \
  -n day20-troubleshooting

kubectl get events \
  -n day20-troubleshooting
```

### Root Cause

The pod referenced a nonexistent image tag:

```text
nginx:day20-invalid-tag-12345
```

Kubernetes attempted to retrieve the image
from Docker Hub but received a NotFound error.

### Resolution

Updated the container image to:

```text
nginx:stable
```

Deleted and recreated the demonstration pod.

### Validation

Record the actual pod status and successful
container startup events after recovery.

### Lessons Learned

1. ErrImagePull indicates an image retrieval failure.
2. ImagePullBackOff indicates Kubernetes is delaying
   additional image pull attempts.
3. ImagePullBackOff does not mean the container crashed.
4. Kubernetes events provide useful registry error details.
5. Verify image names and tags before deployment.
6. Validate recovery after correcting the image reference.

## Lab 4: Pending Pod Troubleshooting

### Objective

### Problem

### Symptoms

### Investigation Commands

### Root Cause

### Resolution

### Validation

### Lessons Learned

## Lab 5: OOMKilled Troubleshooting

### Objective

### Problem

### Symptoms

### Investigation Commands

### Root Cause

### Resolution

### Validation

### Lessons Learned

### Prometheus Verification Results

Successfully verified Kubernetes observability metrics
using Prometheus.

#### Container Restart Counts

All four recovered demonstration containers reported
zero restarts.

#### Container Memory Usage

| Pod | Memory Usage | Memory Limit |
|---|---:|---:|
| crashloop-demo | 0.36 MiB | 64 MiB |
| imagepull-demo | 13.81 MiB | 128 MiB |
| pending-demo | 3.30 MiB | 128 MiB |
| oom-demo | 23.78 MiB | 64 MiB |

#### Pod Readiness

All four pods reported:

```text
kube_pod_status_ready = 1
```

#### OOMKilled Metric

The current OOMKilled termination query returned
no series because the original failing pod had
been deleted and recreated.

The original failure was confirmed earlier through
Kubernetes container status:

```text
Reason: OOMKilled
Exit Code: 137
```

#### Key Findings

1. Prometheus successfully collected metrics from
   kube-state-metrics and kubelet/cAdvisor.
2. All recovered demonstration pods were ready.
3. Current restart counts were zero.
4. Current memory usage was below configured limits.
5. Pod recreation reset the current restart history.
6. Historical incident investigation requires
   appropriate metrics and log retention.