# Day 16: Kubernetes Monitoring and Troubleshooting

**Project:** `devops-hands-on-lab`  
**Environment:** GitHub Codespaces, kind (Kubernetes in Docker)  
**Namespace:** `devops-lab`  
**Working branch:** `feature/day16-k8s-monitoring`  
**Lab evidence date:** 2026-12-23 (UTC)

## Objective and scope

Practice CLI-based Kubernetes monitoring, container log analysis, event inspection, health checks, resource usage inspection, and restart diagnosis. **Prometheus and Grafana installation are planned for Day 17**, not performed on Day 16.

## Environment observed

- Node: `devops-lab-control-plane`, Kubernetes `v1.37.0`, status **Ready**.
- Runtime: `containerd://2.3.4`; kind node based on Debian GNU/Linux 13.
- Workloads: two FastAPI replicas and two Nginx replicas, all `1/1 Running` at inspection.
- FastAPI image: `devops-fastapi:v1`; Nginx image: `nginx:stable`.
- Metrics Server is available: `kubectl top nodes` and `kubectl top pods` returned usage data.

## Monitoring command reference

```bash
# Workload and node state
kubectl get nodes -o wide
kubectl get pods -n devops-lab -o wide
kubectl describe deployment fastapi-app -n devops-lab
kubectl describe node devops-lab-control-plane

# Pod and node usage
kubectl top nodes
kubectl top pods -n devops-lab

# Recent logs across both FastAPI pods
kubectl logs -n devops-lab -l app=fastapi \
  --all-containers=true --prefix=true --tail=20

# Time-scoped logs (last 10 minutes, up to 50 lines per pod)
kubectl logs -n devops-lab -l app=fastapi \
  --since=10m --tail=50 --prefix=true

# Look for common error patterns in the retrieved lines
kubectl logs -n devops-lab -l app=fastapi \
  --tail=200 --prefix=true | grep -Ei 'ERROR|WARNING|Exception|Traceback'

# Previous container's logs (useful after a restart)
kubectl logs -n devops-lab -l app=fastapi \
  --previous --prefix=true --tail=30

# Save a bounded snapshot for later review
kubectl logs -n devops-lab -l app=fastapi \
  --all-containers=true --prefix=true --tail=500 > day16-fastapi-logs.txt
less day16-fastapi-logs.txt

# Event inspection
kubectl get events -n devops-lab --sort-by=.lastTimestamp
kubectl events -n devops-lab --types=Warning
kubectl get events -A --sort-by=.lastTimestamp

# Codespaces host memory and disk
free -h
df -h /workspaces
```

Within `less`, use `g` for top, `G` for bottom, `/word` to search, and `q` to quit. To reduce terminal output loss, adjust VS Code's `terminal.integrated.scrollback` setting (for example, `10000`) for future terminal sessions. Previously discarded terminal lines cannot be recovered using this setting.

## Observed results

| Check | Evidence | Conclusion |
| --- | --- | --- |
| FastAPI health checks | Repeated `GET /health HTTP/1.1` with `200 OK` in both pods | Responding successfully in inspected output |
| Log error filter | No matches for `ERROR`, `WARNING`, `Exception`, `Traceback` in requested last 200 lines per selected pod | No matching patterns in that sample; not proof of zero errors historically |
| Deployment status | `2 desired`, `2 available`, `0 unavailable` | Healthy at inspection |
| Pod state | 2 FastAPI and 2 Nginx, all `1/1 Running` | Healthy at inspection |
| Events | `No resources found`, including across all namespaces | No retained events at query time; historical events may have expired |
| Node conditions | `Ready=True`; `MemoryPressure=False`, `DiskPressure=False`, `PIDPressure=False` | Healthy at inspection |
| Host memory | 7.8 GiB total; approximately 2.7 GiB available on latest snapshot | No immediate host memory pressure evident |
| Node usage | 133m CPU (6%), 886Mi memory (11%) in earlier snapshot | Low usage at that moment |

### Pod resource usage snapshot

| Pod | CPU | Memory | Configured CPU limit | Configured memory limit |
| --- | ---: | ---: | ---: | ---: |
| `fastapi-app-5fd6dff775-w28jv` | 2m | 43Mi | 250m | 256Mi |
| `fastapi-app-5fd6dff775-z4wff` | 2m | 39Mi | 250m | 256Mi |
| `nginx-app-67684d45f9-dmcw4` | 0m | 4Mi | 200m | 128Mi |
| `nginx-app-67684d45f9-rm72d` | 0m | 4Mi | 200m | 128Mi |

`0m` reflects displayed precision, not necessarily absolute zero CPU use. Metrics are snapshots, not historical trends.

## Restart investigation

**Observed:** FastAPI containers each had 1 prior restart; Nginx containers each had 2. Two inspected containers recorded:

```text
FastAPI last state: Terminated, Reason=Unknown, Exit Code=255
FastAPI previous finish: 2026-12-23 04:49:36 UTC
FastAPI current start:  2026-12-23 04:50:18 UTC

Nginx last state: Terminated, Reason=Unknown, Exit Code=255
Nginx previous finish: 2026-12-23 04:49:36 UTC
Nginx current start:  2026-12-23 04:50:17 UTC

kind node Docker container:
StartedAt=2026-12-23T04:49:26.278246689Z
RestartCount=0
```

**Assessment:** The matching termination timestamps and kind node container start time strongly point toward a *shared node/runtime environment interruption* rather than independently observed application errors. `RestartCount=0` is Docker's reported container restart counter and does not, alone, establish the cause of the node's start. `Unknown` and exit code `255` do not prove a particular root cause. No retained events were available to corroborate the interruption. All inspected workloads recovered and were ready.

**Follow-up if the issue recurs:** Capture events promptly, inspect `kubectl logs --previous`, check pod `Last State`, inspect the kind node Docker/container runtime logs around the time of failure, and correlate with Codespaces lifecycle. Avoid changing application limits or restarting workloads solely because historical counters are nonzero.

## Resource requests, limits and probes

- FastAPI requests: `cpu=50m`, `memory=64Mi` per pod; limits: `cpu=250m`, `memory=256Mi` per pod.
- FastAPI probe routes: `/health` on port `8000`.
- Liveness period: 10s; readiness period: 5s; startup period: 5s (with their respective initial delays, timeouts, and thresholds configured).
- FastAPI seccomp profile: `RuntimeDefault`.
- Nginx requests: `cpu=50m`, `memory=64Mi` per pod; limits: `cpu=200m`, `memory=128Mi` per pod.

## Day 16 conclusion

**Completed:** CLI logs and filtering, previous logs, node/pod health checks, events lookup, deployment inspection, CPU and memory snapshots, and resource/probe verification. Restart investigation produced a plausible environment-level explanation but not a proven root cause. Cluster currently healthy based on supplied output.

**Day 17 scope:** Install/configure Prometheus and Grafana (subject to checking available Codespaces resources); collect time-series metrics, connect a Grafana data source, build a simple dashboard, and explore alerting. Contrast snapshot-based CLI monitoring with persistent metrics and visualization.

## References

- Kubernetes `kubectl logs`: https://kubernetes.io/docs/reference/kubectl/generated/kubectl_logs/
- Kubernetes `kubectl top pod`: https://kubernetes.io/docs/reference/kubectl/generated/kubectl_top/kubectl_top_pod/
- Prometheus overview: https://prometheus.io/docs/introduction/overview/
- Grafana dashboards: https://grafana.com/docs/grafana/latest/visualizations/dashboards/