# Day 26: Kubernetes Resource Requests, Limits, ResourceQuota and LimitRange

## 1. Objective

The objective of Day 26 was to understand and implement Kubernetes resource management using CPU and memory requests, limits, ResourceQuota, and LimitRange.

The lab demonstrates how Kubernetes schedules workloads based on resource requests, enforces resource constraints, and rejects workloads that violate namespace policies.

### Learning objectives

- Understand CPU and memory requests.
- Configure CPU and memory limits.
- Implement namespace-level ResourceQuota.
- Configure container-level LimitRange.
- Test automatic resource defaults.
- Troubleshoot resource admission failures.
- Verify namespace resource utilization.
- Document practical Kubernetes resource governance.

---

## 2. Lab Environment

| Component | Configuration |
|---|---|
| Repository | devops-hands-on-lab |
| Kubernetes distribution | kind |
| Kubernetes version | v1.37.0 |
| Node | devops-lab-control-plane |
| Namespace | day26-resource-lab |
| Container runtime | containerd |
| Container image | nginx:stable |
| Development environment | GitHub Codespaces |
| Original feature branch | feature/day26-k8s-resource-management |

### Kubernetes node capacity

The following values were observed before deploying the Day 26 workloads.

| Resource | Capacity |
|---|---|
| CPU | 2 CPUs |
| Memory | 8132860Ki |
| Maximum Pods | 110 |

Initial allocated resources:

| Resource | Requests | Limits |
|---|---|---|
| CPU | 950m | 0 |
| Memory | 290Mi | 340Mi |

These values represent the initial node state, not the final namespace resource usage.

### Verify the cluster

```bash
kubectl get nodes

kubectl get namespaces

kubectl get pods -A

kubectl describe node devops-lab-control-plane
```

### Observed result

The Kubernetes node was Ready.

No memory, disk, or PID pressure was reported.

---

## 3. Understanding Kubernetes Resource Requests and Limits

Kubernetes uses resource requests and limits to manage workload resource allocation.

### Resource Requests

A resource request specifies the amount of CPU or memory Kubernetes considers when scheduling a Pod.

For example:

```yaml
requests:
  cpu: "100m"
  memory: "64Mi"
```

Explanation:

- `100m` means 100 millicores, equivalent to 0.1 CPU.
- `64Mi` means 64 mebibytes of memory.

The scheduler considers resource requests when determining whether a Pod can fit on a node.

### Resource Limits

A resource limit specifies the maximum resource usage permitted for a container.

Example:

```yaml
limits:
  cpu: "200m"
  memory: "128Mi"
```

Explanation:

- CPU usage can be throttled when a container reaches its CPU limit.
- Exceeding a memory limit can result in an OOM kill.

### Requests vs Limits

| Feature | Request | Limit |
|---|---|---|
| Purpose | Scheduling and resource allocation | Resource usage restriction |
| CPU | Used by scheduler | Can cause throttling |
| Memory | Used by scheduler | Can cause OOM termination |
| Configuration | resources.requests | resources.limits |

---

## 4. Create the Lab Namespace

A dedicated namespace was created to isolate the Day 26 exercises.

```bash
kubectl create namespace day26-resource-lab
```

Verification:

```bash
kubectl get namespace day26-resource-lab
```

Observed result:

```text
NAME                 STATUS
day26-resource-lab   Active
```

Using a separate namespace prevented the ResourceQuota and LimitRange experiments from affecting earlier lab namespaces.

---

## 5. Configure Resource Requests and Limits

### Manifest

File:

`kubernetes/day26-resource-management/resource-demo.yaml`

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: resource-demo
  namespace: day26-resource-lab
spec:
  containers:
    - name: nginx
      image: nginx:stable
      resources:
        requests:
          cpu: "100m"
          memory: "64Mi"
        limits:
          cpu: "200m"
          memory: "128Mi"
```

### Deploy the Pod

```bash
kubectl apply \
  -f kubernetes/day26-resource-management/resource-demo.yaml
```

### Verify

```bash
kubectl get pods -n day26-resource-lab
```

```bash
kubectl describe pod resource-demo \
  -n day26-resource-lab
```

### Observed result

```text
Name: resource-demo
Status: Running
Ready: True
Restart Count: 0

Limits:
  cpu:     200m
  memory:  128Mi

Requests:
  cpu:     100m
  memory:  64Mi

QoS Class: Burstable
```

### Learning

The Pod was classified as Burstable because its resource requests and limits were different.

---

## 6. Implement Kubernetes ResourceQuota

ResourceQuota restricts aggregate resource allocation within a namespace.

### Manifest

File:

`kubernetes/day26-resource-management/resource-quota.yaml`

```yaml
apiVersion: v1
kind: ResourceQuota
metadata:
  name: day26-resource-quota
  namespace: day26-resource-lab
spec:
  hard:
    requests.cpu: "500m"
    requests.memory: "512Mi"
    limits.cpu: "1"
    limits.memory: "1Gi"
    pods: "5"
```

### Apply

```bash
kubectl apply \
  -f kubernetes/day26-resource-management/resource-quota.yaml
```

### Verify

```bash
kubectl get resourcequota -n day26-resource-lab
```

```bash
kubectl describe resourcequota day26-resource-quota \
  -n day26-resource-lab
```

### Initial observed usage

| Resource | Used | Hard |
|---|---|---|
| requests.cpu | 100m | 500m |
| requests.memory | 64Mi | 512Mi |
| limits.cpu | 200m | 1 |
| limits.memory | 128Mi | 1Gi |
| pods | 1 | 5 |

The namespace was operating within its configured quota.

---

## 7. ResourceQuota Enforcement Test

### Objective

Verify that Kubernetes rejects a Pod when its resource requests exceed the namespace quota.

### Test manifest

File:

`kubernetes/day26-resource-management/quota-exceeded.yaml`

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: quota-exceeded
  namespace: day26-resource-lab
spec:
  containers:
    - name: nginx
      image: nginx:stable
      resources:
        requests:
          cpu: "600m"
          memory: "64Mi"
        limits:
          cpu: "700m"
          memory: "128Mi"
```

### Attempt deployment

```bash
kubectl apply \
  -f kubernetes/day26-resource-management/quota-exceeded.yaml
```

### Actual error

```text
Error from server (Forbidden):
pods "quota-exceeded" is forbidden:
exceeded quota: day26-resource-quota,
requested: requests.cpu=600m,
used: requests.cpu=100m,
limited: requests.cpu=500m
```

### Root cause

Existing CPU request:

```text
100m
```

New CPU request:

```text
600m
```

Combined request:

```text
700m
```

Namespace quota:

```text
500m
```

Since the combined request exceeded the quota, Kubernetes rejected the Pod.

### Verification

```bash
kubectl get pods -n day26-resource-lab
```

The `quota-exceeded` Pod was not created.

### Learning

ResourceQuota violations are admission failures.

The Pod is rejected before scheduling and does not enter the Pending state.

---

## 8. Implement Kubernetes LimitRange

LimitRange defines resource constraints and defaults for containers within a namespace.

### Manifest

File:

`kubernetes/day26-resource-management/limit-range.yaml`

```yaml
apiVersion: v1
kind: LimitRange
metadata:
  name: day26-limit-range
  namespace: day26-resource-lab
spec:
  limits:
    - type: Container
      min:
        cpu: "50m"
        memory: "32Mi"
      max:
        cpu: "300m"
        memory: "256Mi"
      defaultRequest:
        cpu: "100m"
        memory: "64Mi"
      default:
        cpu: "200m"
        memory: "128Mi"
```

### Apply

```bash
kubectl apply \
  -f kubernetes/day26-resource-management/limit-range.yaml
```

### Verify

```bash
kubectl describe limitrange day26-limit-range \
  -n day26-resource-lab
```

### Observed configuration

| Setting | CPU | Memory |
|---|---|---|
| Minimum | 50m | 32Mi |
| Maximum | 300m | 256Mi |
| Default request | 100m | 64Mi |
| Default limit | 200m | 128Mi |

---

## 9. Test Automatic Resource Defaults

### Objective

Verify that LimitRange automatically assigns default resources to containers that do not explicitly specify them.

### Manifest

File:

`kubernetes/day26-resource-management/default-resource-pod.yaml`

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: default-resource-pod
  namespace: day26-resource-lab
spec:
  containers:
    - name: nginx
      image: nginx:stable
```

### Deploy

```bash
kubectl apply \
  -f kubernetes/day26-resource-management/default-resource-pod.yaml
```

### Verify

```bash
kubectl get pod default-resource-pod \
  -n day26-resource-lab \
  -o yaml
```

### Actual observed configuration

```yaml
resources:
  limits:
    cpu: 200m
    memory: 128Mi
  requests:
    cpu: 100m
    memory: 64Mi
```

The Pod also contained the following annotation:

```text
kubernetes.io/limit-ranger:
LimitRanger plugin set: cpu, memory request for container nginx;
cpu, memory limit for container nginx
```

### Learning

LimitRange automatically populated missing container resource requests and limits.

ResourceQuota subsequently accounted for those assigned values.

---

## 10. LimitRange Enforcement Test

### Objective

Verify that Kubernetes rejects a container whose CPU limit exceeds the configured maximum.

### Manifest

File:

`kubernetes/day26-resource-management/limit-exceeded.yaml`

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: limit-exceeded
  namespace: day26-resource-lab
spec:
  containers:
    - name: nginx
      image: nginx:stable
      resources:
        requests:
          cpu: "100m"
          memory: "64Mi"
        limits:
          cpu: "500m"
          memory: "128Mi"
```

### Attempt deployment

```bash
kubectl apply \
  -f kubernetes/day26-resource-management/limit-exceeded.yaml
```

### Actual error

```text
Error from server (Forbidden):
pods "limit-exceeded" is forbidden:
maximum cpu usage per Container is 300m,
but limit is 500m
```

### Root cause

Configured maximum CPU limit:

```text
300m
```

Requested container CPU limit:

```text
500m
```

The container exceeded the allowed maximum.

### Learning

LimitRange enforces container-level resource constraints during admission.

---

## 11. Deploy a Valid Resource-Constrained Pod

### Objective

Verify successful deployment when resource settings satisfy both ResourceQuota and LimitRange.

### Manifest

File:

`kubernetes/day26-resource-management/valid-resource-pod.yaml`

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: valid-resource-pod
  namespace: day26-resource-lab
spec:
  containers:
    - name: nginx
      image: nginx:stable
      resources:
        requests:
          cpu: "100m"
          memory: "64Mi"
        limits:
          cpu: "200m"
          memory: "128Mi"
```

### Deploy

```bash
kubectl apply \
  -f kubernetes/day26-resource-management/valid-resource-pod.yaml
```

### Verify

```bash
kubectl get pods -n day26-resource-lab
```

### Actual result

```text
NAME                   READY   STATUS    RESTARTS
default-resource-pod   1/1     Running   0
resource-demo          1/1     Running   0
valid-resource-pod     1/1     Running   0
```

All three Pods were running successfully.

---

## 12. Final ResourceQuota Utilization

Command:

```bash
kubectl describe resourcequota day26-resource-quota \
  -n day26-resource-lab
```

### Actual result

| Resource | Used | Hard |
|---|---|---|
| requests.cpu | 300m | 500m |
| requests.memory | 192Mi | 512Mi |
| limits.cpu | 600m | 1 |
| limits.memory | 384Mi | 1Gi |
| pods | 3 | 5 |

All resource allocations remained within the namespace quota.

---

## 13. Troubleshooting Summary

### Issue 1: Metrics API Not Available

Command:

```bash
kubectl top nodes
kubectl top pods -A
```

Observed error:

```text
error: Metrics API not available
```

Cause:

The Metrics API was unavailable in the lab cluster.

Resolution:

Continued the ResourceQuota and LimitRange exercises without Metrics Server.

ResourceQuota accounting was verified using `kubectl describe resourcequota`.

### Issue 2: ResourceQuota Exceeded

Error:

```text
exceeded quota: day26-resource-quota
```

Cause:

The new Pod requested more CPU than the remaining namespace quota.

Resolution:

Use resource requests within the configured quota or adjust the quota when justified.

### Issue 3: LimitRange Exceeded

Error:

```text
maximum cpu usage per Container is 300m,
but limit is 500m
```

Cause:

The container CPU limit exceeded the configured maximum.

Resolution:

Set the container CPU limit within the allowed range.

### Issue 4: JSONPath Output Was Empty

Command:

```bash
kubectl get pod default-resource-pod \
  -n day26-resource-lab \
  -o jsonpath='{.spec.containers[0].resources}'
```

Observed:

No visible output.

Alternative verification:

```bash
kubectl get pod default-resource-pod \
  -n day26-resource-lab \
  -o yaml
```

Result:

Confirmed automatic CPU and memory resource assignment.

---

## 14. YAML Validation

The following manifests were checked using client-side dry-run:

```bash
kubectl apply --dry-run=client \
  -f kubernetes/day26-resource-management/resource-demo.yaml

kubectl apply --dry-run=client \
  -f kubernetes/day26-resource-management/resource-quota.yaml

kubectl apply --dry-run=client \
  -f kubernetes/day26-resource-management/limit-range.yaml
```

Observed results:

```text
pod/resource-demo unchanged (dry run)

resourcequota/day26-resource-quota unchanged (dry run)

limitrange/day26-limit-range unchanged (dry run)
```

Client-side dry-run provides basic validation but does not guarantee successful scheduling or admission.

---

## 15. ResourceQuota vs LimitRange

| Feature | ResourceQuota | LimitRange |
|---|---|---|
| Scope | Namespace aggregate | Individual container |
| CPU requests | Total namespace allocation | Minimum/default constraints |
| CPU limits | Total namespace allocation | Maximum/default constraints |
| Memory | Aggregate allocation | Individual container constraints |
| Pod count | Can restrict Pod count | Not used for Pod count in this lab |
| Enforcement | Admission | Admission |

Both policies complement each other.

ResourceQuota controls aggregate namespace allocation, while LimitRange controls resource settings for individual containers.

---

## 16. Key Learnings

1. CPU and memory requests influence Pod scheduling.
2. CPU limits can cause throttling.
3. Memory limits can result in OOM termination.
4. ResourceQuota controls aggregate namespace resource allocation.
5. LimitRange enforces minimum and maximum resource constraints.
6. LimitRange can automatically assign resource defaults.
7. ResourceQuota and LimitRange work together.
8. Resource policy violations can reject workloads during admission.
9. ResourceQuota accounting does not require Metrics Server.
10. Kubernetes resource governance helps prevent uncontrolled resource allocation.

---

## 17. GitHub Pull Requests

### Kubernetes implementation

Pull Request: #33

Status: Merged

Included seven Kubernetes YAML manifests.

### Initial documentation

Pull Request: #34

Status: Merged

Created the initial Day 26 documentation structure.

### Documentation enhancement

Expanded this README to include practical exercises, observed results, troubleshooting scenarios, and key learnings.

---

## 18. Conclusion

Day 26 successfully demonstrated Kubernetes resource governance using CPU and memory requests, limits, ResourceQuota, and LimitRange.

The lab included successful Pod deployments, automatic resource assignment, namespace quota enforcement, and container resource validation.

Both successful and rejected workload scenarios were tested.

These exercises strengthened practical understanding of Kubernetes workload scheduling, resource allocation, admission control, and troubleshooting.