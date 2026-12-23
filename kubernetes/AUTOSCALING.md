# Day 14: Kubernetes Horizontal Pod Autoscaling (HPA)

> Hands-on reference for `devops-hands-on-lab` | Completed: 23 December 2026 | Environment: GitHub Codespaces + single-node Kind Kubernetes v1.37.0
>
> **Scope:** This document records the lab that was actually performed. Example outputs and future production recommendations are identified separately. This is a learning environment, not a production deployment guide.

## 1. Learning outcomes

- Understand horizontal, vertical, and node autoscaling.
- Install and troubleshoot Metrics Server in a disposable Kind lab.
- Explain CPU requests versus CPU limits and the calculation of HPA utilization.
- Define an `autoscaling/v2` CPU-based HPA for the existing FastAPI Deployment.
- Produce bounded CPU load; observe scale-out and scale-in.
- Interpret HPA conditions, events, and replica boundaries.
- Troubleshoot autoscaling problems and distinguish lab-only security exceptions from production practice.

## 2. Environment and actual configuration

| Item | Value verified in this lab |
| --- | --- |
| Repository | `devops-hands-on-lab` |
| Kind context | `kind-devops-lab` |
| Kubernetes version | `v1.37.0` |
| Node | `devops-lab-control-plane` (one node) |
| Namespace | `devops-lab` |
| Application Deployment | `fastapi-app` |
| Container | `fastapi` |
| Image | `devops-fastapi:v1` (`IfNotPresent`) |
| Initial replicas | 2 |
| Container CPU request / limit | `50m` / `250m` |
| Container memory request / limit | `64Mi` / `256Mi` |
| HPA | `fastapi-hpa` |
| HPA minimum / maximum | 2 / 4 replicas |
| HPA target | 60% mean CPU utilization **of CPU requests** |
| HPA manifest | `kubernetes/fastapi-hpa.yaml` |
| Deployment manifest | `kubernetes/fastapi-deployment.yaml` |
| Day 14 PR | #16, merged into `main` at `2bdecc7` |
| Day 14 change commit | `1807e88` |

The Deployment also used startup, readiness and liveness probes, a limited revision history, a rolling-update strategy, and non-root container security settings. These were inherited from earlier project work, not introduced by Day 14.

## 3. Autoscaling concepts

### Horizontal versus vertical versus node scaling

- **HPA (Horizontal Pod Autoscaler):** Changes the replica count of a scalable workload such as a Deployment based on resource or supported custom/external metrics.
- **VPA (Vertical Pod Autoscaler):** Adjusts or recommends container resource requests; it is a separate add-on and is not part of this lab.
- **Node autoscaling:** Adds/removes cluster capacity (nodes); adding Pods through HPA does **not** add nodes.

A simple conceptual pipeline:

`Kubelet resource metrics -> Metrics Server -> Kubernetes Resource Metrics API -> HPA controller -> Deployment desired replicas -> ReplicaSet -> Pods`

Metrics Server provides recent CPU/memory metrics used by `kubectl top` and resource-based HPA. It is **not** a historical metrics platform; use a monitoring stack such as Prometheus to retain history and build alerts.

### CPU requests, limits and millicores

- `1000m` = one CPU core; `50m` = 0.05 core; `250m` = 0.25 core.
- **Request**: Resource amount used for scheduling, and the denominator for CPU-utilization-based HPA.
- **Limit**: Upper CPU consumption bound enforced by throttling; it is **not** the HPA utilization denominator.

For this FastAPI container:

`CPU utilization (%) = measured CPU / 50m x 100`

Examples:

| Measured average CPU per Pod | Utilization of 50m request |
| ---: | ---: |
| `2m` | `4%` |
| `30m` | `60%` |
| `50m` | `100%` |
| `125m` | `250%` |

CPU target percentages above 100% are possible: a Pod can consume more CPU than its *request*, up to its configured *limit*.

### Simplified HPA replica calculation

`desiredReplicas = ceil(currentReplicas x currentUtilization / targetUtilization)`

For example, if there are 2 Pods, the calculated mean utilization is 120%, and the target is 60%:

`ceil(2 x 120 / 60) = 4`

This is simplified. In practice, the controller accounts for tolerance, missing or not-yet-ready Pod metrics, stabilization windows, scaling policies, and configured minimum/maximum replicas. **Do not expect every observed metric update to immediately change the replica count.**

## 4. Baseline and initial failure diagnosis

Check the active cluster and running application:

```bash
kubectl config current-context
kubectl get nodes
kubectl get deployments,pods -n devops-lab
kubectl get deployment fastapi-app -n devops-lab -o yaml
```

Initially, these commands failed:

```bash
kubectl top nodes
kubectl top pods -n devops-lab
```

Observed error:

```text
error: Metrics API not available
```

What this means: the Kubernetes API could be reachable while the resource metrics API was not installed or available.

The investigation showed that neither the Metrics Server Deployment nor its APIService existed:

```bash
kubectl get deployment metrics-server -n kube-system
kubectl get pods -n kube-system
kubectl get apiservice v1beta1.metrics.k8s.io
```

## 5. Metrics Server installation and troubleshooting

### Install (lab)

```bash
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
```

The upstream manifest installed a Deployment, Service, RBAC resources and `v1beta1.metrics.k8s.io` APIService. For repeatable or production deployment, **pin and review a compatible release instead of relying on `latest`**.

Verify:

```bash
kubectl get deployment metrics-server -n kube-system
kubectl get pods -n kube-system
kubectl get apiservice v1beta1.metrics.k8s.io
kubectl logs -n kube-system deployment/metrics-server --tail=50
```

### Actual error found in the lab

After installation, the pod was `0/1` and APIService showed `False (MissingEndpoints)`. Logs showed:

```text
tls: failed to verify certificate: x509: cannot validate certificate for 172.18.0.2 because it doesn't contain any IP SANs
```

Interpretation: Metrics Server could not validate the Kind kubelet's serving certificate when connecting using its IP. As a consequence it could not scrape metrics, and its readiness checks did not become healthy.

### Lab-only workaround used

**Only for an isolated, disposable Kind cluster** after confirming the certificate error:

```bash
kubectl patch deployment metrics-server \
  -n kube-system \
  --type=json \
  -p='[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]'
```

This disables validation of the kubelet serving certificate. **Do not use that workaround as a production baseline.** In production, configure properly trusted kubelet serving certificates and verify connections securely.

The patch was applied to the **live cluster**, not to this repository's manifests. Reinstalling Metrics Server from an upstream manifest may overwrite it.

Verify rollout and metrics after the patch:

```bash
kubectl rollout status deployment/metrics-server -n kube-system --timeout=120s
kubectl get apiservice v1beta1.metrics.k8s.io
kubectl top nodes
kubectl top pods -n devops-lab
```

Observed success:

```text
v1beta1.metrics.k8s.io  kube-system/metrics-server  True
```

Actual post-fix measurements included node CPU `126m` and memory `1157Mi`; each FastAPI Pod showed about `2m` CPU and `46-48Mi` memory. These are snapshots, not capacity guarantees.

### Codespaces/Kind lifecycle note

The control-plane Docker container had been stopped when Codespaces paused. After restarting it and exporting the Kind kubeconfig, the node returned `Ready`. Some existing Pods temporarily reported `Unknown`, then recovered. Commands used:

```bash
docker start devops-lab-control-plane
kind export kubeconfig --name devops-lab
kubectl get nodes
kubectl get pods -n devops-lab
```

Avoid recreating a functioning Kind cluster unnecessarily; local images and test infrastructure may not persist across recreation.

## 6. Deployment resource settings and HPA manifest

Relevant settings in `kubernetes/fastapi-deployment.yaml`:

```yaml
resources:
  requests:
    cpu: "50m"
    memory: "64Mi"
  limits:
    cpu: "250m"
    memory: "256Mi"
```

The exact committed Day 14 HPA configuration is:

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: fastapi-hpa
  namespace: devops-lab
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: fastapi-app
  minReplicas: 2
  maxReplicas: 4
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 60
```

Why these fields matter:

- `scaleTargetRef` attaches the HPA to the existing `fastapi-app` Deployment.
- `minReplicas` keeps at least two replicas.
- `maxReplicas` caps scale-out at four replicas, appropriate for this small one-node lab.
- `averageUtilization: 60` targets mean CPU usage equal to 60% of each Pod's requested CPU.

### Apply and inspect

```bash
kubectl apply --dry-run=server -f kubernetes/fastapi-hpa.yaml
kubectl apply -f kubernetes/fastapi-hpa.yaml
kubectl get hpa -n devops-lab
kubectl describe hpa fastapi-hpa -n devops-lab
```

Initial observed HPA status:

```text
fastapi-hpa  Deployment/fastapi-app  cpu: 4%/60%  2  4  2
```

In `kubectl describe`, `ScalingActive=True` with `ValidMetricFound` confirmed the controller could calculate a desired replica count from available CPU metrics.

## 7. Bounded CPU-load test performed

Open two terminals. Terminal 1 watches HPA changes:

```bash
kubectl get hpa fastapi-hpa -n devops-lab -w
```

Terminal 2 selects a running FastAPI Pod:

```bash
POD=$(kubectl get pods -n devops-lab \
  -l app=fastapi \
  --field-selector=status.phase=Running \
  -o jsonpath='{.items[0].metadata.name}')
echo "$POD"
```

Then runs a bounded CPU-intensive Python loop inside **one** Pod:

```bash
kubectl exec -n devops-lab "$POD" -c fastapi -- \
  python -c 'import time; end=time.monotonic()+90; x=0
while time.monotonic()<end:
    x=(x+1)%1000000
print("CPU test complete")'
```

This test assumes the application container includes Python. It does not alter application source or require a new image. It temporarily consumes CPU; run it only in a disposable lab. The original session was interrupted with Ctrl+C, but the monitored metrics and HPA events confirmed scale-out during the test. Ctrl+C on a `kubectl exec` session is **not proof** that a child process has terminated remotely; confirm resource usage returns to baseline before concluding the test.

Check actual Pods and resource usage in another terminal:

```bash
kubectl get pods -n devops-lab -l app=fastapi
kubectl top pods -n devops-lab
kubectl get deployment fastapi-app -n devops-lab
kubectl describe hpa fastapi-hpa -n devops-lab
```

## 8. Actual observed scaling evidence

Terminal watch sequence (selected lines, values recorded in the user's lab):

| CPU target display | Observed replicas | Meaning |
| --- | ---: | --- |
| `4%/60%` | 2 | Idle baseline |
| `40%/60%` | 2 | Below target |
| `252%/60%` | 2 | CPU spike detected, controller response not yet reflected |
| `253%/60%` | 4 | Scale-out observed |
| `169%/60%` | 4 | Still high CPU |
| `128%/60%` | 4 | Still high CPU |
| `39%/60%` | 4 | Load falling; downscale stabilization applies |
| `4%/60%` | 4 | Low load, replicas retained temporarily |
| `4%/60%` | 3 | Scale-in underway |
| `4%/60%` | 2 | Returned to minimum |

HPA events included:

```text
SuccessfulRescale  New size: 4; reason: cpu resource utilization (percentage of request) above target
SuccessfulRescale  New size: 3; reason: All metrics below target
SuccessfulRescale  New size: 2; reason: All metrics below target
```

During scale-out, the Deployment reported `4/4` available. Later, two FastAPI Pods remained running and the HPA again showed `cpu: 4%/60%` with two replicas.

### How to interpret HPA conditions

- `AbleToScale=True`: HPA can access and modify the target's scale.
- `ScalingActive=True / ValidMetricFound`: HPA can calculate scaling based on the metric.
- `ScalingLimited=True / TooManyReplicas`: Calculated desire exceeds configured maximum; cap is enforced.
- `ScalingLimited=True / TooFewReplicas`: Calculated desire is below minimum; floor is enforced.
- `ScaleDownStabilized`: Recent recommendations are used to avoid immediate oscillating downscales.
- `ReadyForNewScale`: Recommended size matches the current size.

A `ScalingLimited=True` condition alone does not mean failure. Interpret its **reason** and actual replica count.

In the default configuration, downscale stabilization typically retains the highest recent recommendation over a 300-second window. This is why replicas can remain elevated after CPU usage drops.

## 9. Troubleshooting checklist

| Symptom | Investigate | Next diagnostic command |
| --- | --- | --- |
| `Metrics API not available` | Metrics Server absent/unhealthy | `kubectl get apiservice v1beta1.metrics.k8s.io` |
| APIService = `False (MissingEndpoints)` | Metrics Server not Ready | `kubectl get pods -n kube-system` |
| Log mentions `x509` / missing IP SAN | Kubelet serving certificate validation | `kubectl logs -n kube-system deploy/metrics-server --tail=50` |
| HPA CPU `<unknown>` | Metrics unavailable or missing CPU requests | `kubectl describe hpa fastapi-hpa -n devops-lab` |
| High CPU but no increase | Metric lag, tolerances, readiness, HPA maximum, or insufficient node capacity | `kubectl describe hpa fastapi-hpa -n devops-lab` and `kubectl get pods -n devops-lab` |
| New Pods `Pending` | Scheduling limits/capacity | `kubectl describe pod <pod-name> -n devops-lab` |
| Replicas remain high after load | Downscale stabilization | `kubectl describe hpa fastapi-hpa -n devops-lab` |
| Pods restart after Codespaces pause | Kind node/container restart | `docker ps -a` and `kubectl get pods -n devops-lab` |

Useful focused checks:

```bash
kubectl get apiservice v1beta1.metrics.k8s.io
kubectl top nodes
kubectl top pods -n devops-lab
kubectl get deployment fastapi-app -n devops-lab -o yaml
kubectl get hpa fastapi-hpa -n devops-lab -o yaml
kubectl describe hpa fastapi-hpa -n devops-lab
kubectl get events -n devops-lab --sort-by=.lastTimestamp
```

## 10. Security and production-readiness notes

This is a successful **lab** demonstration, not a production-certified autoscaling setup.

Before production adoption:

1. Ensure mutually trusted kubelet certificates; never standardize on `--kubelet-insecure-tls`.
2. Version-pin reviewed Metrics Server installation artifacts.
3. Set requests and limits from measured workload behavior rather than copying lab values.
4. Validate readiness/startup probes and graceful shutdown under scale-in.
5. Load-test representative traffic, not just a synthetic CPU loop in one Pod.
6. Monitor latency, error rate, CPU throttling and saturation; CPU alone may be a poor demand proxy.
7. Monitor node capacity and configure node autoscaling separately when required.
8. Define disruption budgets, topology spreading and multiple worker nodes for resilience where appropriate.
9. Review HPA scaling behavior, scaling policies and stabilization windows for traffic patterns.
10. Use centralized historical monitoring and alerting; Metrics Server alone is insufficient.
11. Treat application security contexts and secret handling as independent hardening concerns.

## 11. Reproduce on an existing healthy cluster

This quick runbook assumes Metrics Server is already healthy, your FastAPI Deployment is already deployed, and its image/config/secrets exist (see earlier project days):

```bash
kubectl config current-context
kubectl get nodes
kubectl get pods -n devops-lab
kubectl get apiservice v1beta1.metrics.k8s.io
kubectl top pods -n devops-lab
kubectl apply --dry-run=server -f kubernetes/fastapi-hpa.yaml
kubectl apply -f kubernetes/fastapi-hpa.yaml
kubectl get hpa -n devops-lab
kubectl describe hpa fastapi-hpa -n devops-lab
```

For repeat tests, reuse the bounded load command in Section 7. Do not manually edit Deployment `spec.replicas` while an HPA manages its scale; the HPA will reconcile the replica count.

## 12. Repository history and success criteria

- Day 14 branch: `feature/day14-k8s-hpa`.
- Commit: `1807e88` (`feat: add CPU-based Kubernetes HPA for FastAPI`).
- PR #16 merged into `main`, merge commit `2bdecc7`.
- Final checks: `fastapi-hpa` had `min=2`, `max=4`, `CPU target=60%` in both the committed manifest and live API object.
- Demonstrated: metrics pipeline operative, `2 -> 4` scale-out, `4 -> 3 -> 2` scale-in, and min/max behavior.
- The Kubernetes Autoscaling exercise was hands-on. It was *not* a deployment to AWS EKS or a production workload.

### Suggested accurate interview explanation

> In my GitHub Codespaces Kubernetes lab, I deployed Metrics Server on a single-node Kind cluster and configured a CPU-based Horizontal Pod Autoscaler for a FastAPI Deployment. Each container requested 50 millicores; the HPA target was 60%, with 2 to 4 replicas. I diagnosed an initial kubelet certificate-validation issue, used a lab-only workaround, then generated bounded CPU load. The controller scaled the Deployment from 2 to 4 Pods and later back to 2. I verified the metrics and rescale events using `kubectl top`, `kubectl get hpa`, and `kubectl describe hpa`. This was hands-on lab practice, not production EKS experience.

## 13. References

Official and primary references (reviewed for this documentation):

- [Kubernetes: Horizontal Pod Autoscaling](https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/)
- [Kubernetes: HPA walkthrough](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale-walkthrough/)
- [Kubernetes: Autoscaling Workloads](https://kubernetes.io/docs/concepts/workloads/autoscaling/)
- [Kubernetes: CPU requests and limits](https://kubernetes.io/docs/tasks/configure-pod-container/assign-cpu-resource/)
- [Kubernetes Metrics Server project](https://kubernetes-sigs.github.io/metrics-server/)
- [Metrics Server upstream source](https://github.com/kubernetes-sigs/metrics-server)

---

**Maintainer's note:** The figures and observed events in this file come from the recorded Day 14 terminal outputs. Example calculations and best-practice advice are clearly identified. Keep the document updated if manifests or cluster architecture change.