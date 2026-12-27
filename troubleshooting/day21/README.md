# Day 21: Kubernetes Network Troubleshooting and Service Connectivity

## 1. Objective

The objective of Day 21 was to gain hands-on experience troubleshooting Kubernetes networking, Service connectivity, DNS resolution, EndpointSlices, and NetworkPolicies.

The lab focused on identifying connectivity failures, investigating their causes, applying corrective actions, and validating recovery.

## 2. Lab Environment

| Component | Configuration |
|---|---|
| Development Environment | GitHub Codespaces |
| Kubernetes Cluster | Kind |
| Kubernetes Version | v1.37.0 |
| Cluster Name | devops-lab |
| Namespace | devops-lab |
| Application | Python FastAPI |
| Web Server | Nginx |
| Container Runtime | containerd |
| Networking | Kindnet |
| Debugging Image | nicolaka/netshoot |
| Git Branch | feature/day21-k8s-network-troubleshooting |

### Applications

The namespace contained:

- Two FastAPI application Pods
- Two Nginx application Pods
- One temporary network debugging Pod

### Kubernetes Services

| Service | Type | ClusterIP | Port |
|---|---|---|---|
| fastapi-service | ClusterIP | 10.96.243.116 | 8000 |
| fastapi-nodeport | NodePort | 10.96.230.153 | 8000:30080 |
| nginx-service | ClusterIP | 10.96.208.10 | 80 |

---

## 3. Kubernetes Cluster Verification

### Commands

```bash
kubectl get nodes -o wide
kubectl get pods -n devops-lab -o wide
kubectl get svc -n devops-lab -o wide
kubectl get endpointslices -n devops-lab
```

### Observations

- The Kubernetes control-plane node was Ready.
- FastAPI and Nginx application Pods were Running.
- Kubernetes Services were available.
- EndpointSlices contained the expected backend Pod addresses.

### Learning

A Service can exist even when its application backends are unavailable.

Therefore, Service troubleshooting should include Pod readiness, selectors, ports, and EndpointSlice inspection.

---

## 4. Lab 1: Network Debugging Pod

### Objective

Create a temporary troubleshooting Pod containing networking utilities.

### Command

```bash
kubectl run network-debug \
  -n devops-lab \
  --image=nicolaka/netshoot \
  --restart=Never \
  --command -- sleep 3600
```

### Initial Problem

The Pod initially displayed:

```text
STATUS: ContainerCreating
READY: 0/1
```

Attempting to execute commands returned:

```text
error: unable to upgrade connection:
container not found ("network-debug")
```

### Investigation

```bash
kubectl describe pod network-debug -n devops-lab

kubectl get events -n devops-lab \
  --field-selector involvedObject.name=network-debug \
  --sort-by=.lastTimestamp
```

The events showed:

```text
Scheduled
Pulling
Pulled
Created
Started
```

The container image pull took approximately 97 seconds.

### Resolution

The image pull completed successfully, and Kubernetes started the container.

No configuration changes were required.

### Verification

```bash
kubectl wait \
  --for=condition=Ready \
  pod/network-debug \
  -n devops-lab \
  --timeout=120s
```

Result:

```text
pod/network-debug condition met
```

The Pod subsequently reported:

```text
READY: 1/1
STATUS: Running
RESTARTS: 0
```

### Learning

Before using `kubectl exec`, verify that the target container is running.

A `ContainerCreating` state does not necessarily indicate a permanent failure.

---

## 5. Lab 2: Pod-to-Pod Connectivity

### Objective

Verify direct communication between Kubernetes Pods without using a Service.

### FastAPI Pod Addresses

```text
10.244.0.9
10.244.0.3
```

### Commands

```bash
kubectl exec -n devops-lab network-debug -- \
  curl -v http://10.244.0.9:8000/
```

```bash
kubectl exec -n devops-lab network-debug -- \
  curl -v http://10.244.0.3:8000/
```

### Results

Both requests returned:

```text
HTTP/1.1 200 OK
```

Application response:

```json
{
  "message": "Welcome to my DevOps learning journey",
  "application": "devops-python-app"
}
```

### Learning

Direct Pod IP connectivity helps distinguish Pod networking problems from Service routing or DNS issues.

Pod IP addresses can change when Pods are recreated.

---

## 6. Lab 3: Kubernetes Service Connectivity

### Objective

Verify communication through a Kubernetes ClusterIP Service.

### Command

```bash
kubectl exec -n devops-lab network-debug -- \
  curl -v http://fastapi-service:8000/
```

### Result

```text
Trying 10.96.243.116:8000
Established connection
HTTP/1.1 200 OK
```

### Nginx Service Test

```bash
kubectl exec -n devops-lab network-debug -- \
  curl -I http://nginx-service:80/
```

Result:

```text
HTTP/1.1 200 OK
Server: nginx/1.30.9
```

### Learning

Kubernetes Services provide stable access to application backends.

Clients can communicate using Service DNS names rather than individual Pod IP addresses.

---

## 7. Lab 4: Kubernetes DNS Troubleshooting

### Objective

Verify Kubernetes internal DNS resolution.

### FastAPI DNS Test

```bash
kubectl exec -n devops-lab network-debug -- \
  nslookup fastapi-service
```

Result:

```text
Name: fastapi-service.devops-lab.svc.cluster.local
Address: 10.96.243.116
```

### Nginx DNS Test

```bash
kubectl exec -n devops-lab network-debug -- \
  nslookup nginx-service
```

Result:

```text
Name: nginx-service.devops-lab.svc.cluster.local
Address: 10.96.208.10
```

### DNS Configuration

```bash
kubectl exec -n devops-lab network-debug -- \
  cat /etc/resolv.conf
```

Relevant output:

```text
search devops-lab.svc.cluster.local svc.cluster.local cluster.local
nameserver 10.96.0.10
options ndots:5
```

### Observation

The DNS lookup also displayed:

```text
Got recursion not available from 10.96.0.10
```

Despite this message, Kubernetes Service names resolved successfully.

### Learning

DNS resolution and application connectivity should be tested separately.

A successful DNS lookup confirms name resolution but does not guarantee that the destination application is reachable.

---

## 8. Lab 5: EndpointSlice Verification

### Objective

Verify that Kubernetes Services discover their backend Pods.

### Command

```bash
kubectl get endpointslices -n devops-lab -o wide
```

### Observations

FastAPI endpoints:

```text
10.244.0.9
10.244.0.3
```

Nginx endpoints:

```text
10.244.0.12
10.244.0.7
```

### Learning

EndpointSlices contain backend endpoint information used by Kubernetes Services.

When troubleshooting Service connectivity, verify that the expected Pod IP addresses and ports appear in the EndpointSlices.

---

## 9. Lab 6: Broken Service Selector Troubleshooting

### Scenario

A Kubernetes Service existed and had a ClusterIP, but clients could not connect to the application.

### Step 1: Create an Incorrect Service

Manifest:

`broken-service-incorrect.yaml`

The Service intentionally used:

```yaml
selector:
  app: fastapi-wrong
```

However, the actual application Pods used:

```text
app=fastapi
```

### Step 2: Observe Missing Endpoints

```bash
kubectl describe svc fastapi-broken-service -n devops-lab
```

Result:

```text
Selector: app=fastapi-wrong
Endpoints: <none>
```

EndpointSlice inspection:

```bash
kubectl get endpointslices -n devops-lab \
  -l kubernetes.io/service-name=fastapi-broken-service
```

Result:

```text
PORTS: <unset>
ENDPOINTS: <unset>
```

### Step 3: Reproduce Connectivity Failure

```bash
kubectl exec -n devops-lab network-debug -- \
  curl -v --connect-timeout 5 --max-time 10 \
  http://fastapi-broken-service:8000/
```

Result:

```text
Connection refused
curl: (7) Failed to connect
```

The Service name resolved to:

```text
10.96.250.119
```

This confirmed that DNS resolution worked, but Service connectivity failed.

### Step 4: Identify Root Cause

Check Pod labels:

```bash
kubectl get pods -n devops-lab --show-labels
```

Actual label:

```text
app=fastapi
```

Incorrect Service selector:

```text
app=fastapi-wrong
```

### Root Cause

The Service selector did not match the FastAPI Pod labels.

Consequently, the Service had no usable backend endpoints.

### Step 5: Correct the Selector

Updated manifest:

`broken-service.yaml`

Correct configuration:

```yaml
selector:
  app: fastapi
```

Apply:

```bash
kubectl apply -f troubleshooting/day21/broken-service.yaml
```

### Step 6: Verify Recovery

```bash
kubectl describe svc fastapi-broken-service -n devops-lab
```

Result:

```text
Endpoints: 10.244.0.9:8000,10.244.0.3:8000
```

Connectivity test:

```bash
kubectl exec -n devops-lab network-debug -- \
  curl -v http://fastapi-broken-service:8000/
```

Result:

```text
HTTP/1.1 200 OK
```

### Resolution

Correcting the Service selector restored the expected backend endpoints and application connectivity.

---

## 10. Lab 7: NetworkPolicy Troubleshooting

### Objective

Investigate the effect of a deny-ingress NetworkPolicy on FastAPI connectivity.

### Step 1: Inspect Cluster Networking

```bash
kubectl get pods -n kube-system -o wide
```

```bash
docker exec devops-lab-control-plane \
  ls -l /etc/cni/net.d/
```

```bash
docker exec devops-lab-control-plane \
  sh -c 'cat /etc/cni/net.d/*'
```

The cluster contained:

```text
kindnet
```

The CNI configuration file was:

```text
10-kindnet.conflist
```

The configured Pod subnet was:

```text
10.244.0.0/24
```

Initially:

```bash
kubectl get networkpolicy -A
```

Result:

```text
No resources found
```

### Step 2: Verify Baseline Connectivity

```bash
kubectl exec -n devops-lab network-debug -- \
  curl -sS -o /dev/null -w "%{http_code}\n" \
  --connect-timeout 5 --max-time 10 \
  http://fastapi-service:8000/
```

Result:

```text
200
```

### Step 3: Create a Deny-Ingress Policy

Manifest:

`deny-fastapi-ingress.yaml`

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: deny-fastapi-ingress
  namespace: devops-lab
spec:
  podSelector:
    matchLabels:
      app: fastapi
  policyTypes:
    - Ingress
```

Apply:

```bash
kubectl apply -f troubleshooting/day21/deny-fastapi-ingress.yaml
```

### Step 4: Verify Policy Creation

```bash
kubectl describe networkpolicy deny-fastapi-ingress \
  -n devops-lab
```

Relevant output:

```text
PodSelector: app=fastapi
Allowing ingress traffic: <none>
Policy Types: Ingress
```

### Step 5: Test Connectivity

```bash
kubectl exec -n devops-lab network-debug -- \
  curl -v --connect-timeout 5 --max-time 10 \
  http://fastapi-service:8000/
```

Result:

```text
Connection timed out after 5001 milliseconds
curl: (28) Connection timed out
```

### Observation

The request succeeded before applying the policy and timed out while the policy existed.

This behavior was consistent with ingress traffic being restricted.

However, the exact enforcement mechanism was not independently verified.

### Step 6: Remove the NetworkPolicy

```bash
kubectl delete -f troubleshooting/day21/deny-fastapi-ingress.yaml
```

Verify:

```bash
kubectl get networkpolicy -n devops-lab
```

Result:

```text
No resources found in devops-lab namespace.
```

### Step 7: Verify Connectivity Recovery

An initial HEAD request returned:

```text
HTTP/1.1 405 Method Not Allowed
allow: GET
```

This indicated that the application was reachable but did not support HEAD requests on the tested route.

A subsequent GET request returned:

```text
200
```

### Learning

- NetworkPolicy resources define traffic restrictions.
- Enforcement depends on the networking implementation.
- A successful policy creation does not independently prove enforcement.
- Connectivity tests should be performed before and after policy changes.
- HTTP 405 indicates an unsupported HTTP method, not necessarily a network connectivity failure.

---

## 11. Troubleshooting Summary

| Issue | Observation | Investigation | Resolution |
|---|---|---|---|
| Debug Pod not ready | ContainerCreating | Pod events | Image pull completed |
| kubectl exec failed | Container not found | Container status | Executed after Pod became Ready |
| Broken Service | Connection refused | Service selector and EndpointSlice | Corrected selector |
| Missing endpoints | No backend addresses | Compared Pod labels and selectors | Matched `app=fastapi` |
| NetworkPolicy test | Connection timeout | Policy inspection and connectivity tests | Removed test policy |
| HTTP 405 | Method Not Allowed | HTTP response headers | Used GET instead of HEAD |

---

## 12. Key Learnings

During Day 21, I practiced:

1. Kubernetes Pod-to-Pod networking.
2. ClusterIP Service connectivity.
3. Kubernetes Service DNS resolution.
4. EndpointSlice troubleshooting.
5. Identifying Service selector mismatches.
6. Diagnosing connectivity failures using curl.
7. Understanding HTTP errors versus network failures.
8. Inspecting Kind networking configuration.
9. Creating and testing Kubernetes NetworkPolicies.
10. Validating application recovery after configuration changes.

---

## 13. Production Troubleshooting Approach

When investigating Kubernetes Service connectivity failures, I would follow this approach:

1. Verify application Pod health and readiness.
2. Check Service configuration and exposed ports.
3. Compare Service selectors with Pod labels.
4. Inspect EndpointSlices.
5. Test direct Pod IP connectivity.
6. Test Service ClusterIP connectivity.
7. Verify Service DNS resolution.
8. Inspect NetworkPolicies and the CNI implementation.
9. Review relevant application and networking logs.
10. Apply the appropriate correction and verify recovery.

For production incidents, I would also consider recent changes, impact assessment, rollback options, and communication with affected teams.

---

## 14. Conclusion

Day 21 provided practical experience investigating Kubernetes networking and Service connectivity problems.

I successfully reproduced and resolved a Service selector mismatch, verified Pod-to-Pod and Service connectivity, investigated Kubernetes DNS and EndpointSlices, and tested the effects of a deny-ingress NetworkPolicy.

The exercises reinforced the importance of systematic troubleshooting, validating assumptions with actual command output, and verifying recovery after configuration changes.

## Files

- `README.md`: Day 21 troubleshooting documentation.
- `broken-service-incorrect.yaml`: Intentionally incorrect Service configuration.
- `broken-service.yaml`: Corrected Service configuration.
- `deny-fastapi-ingress.yaml`: NetworkPolicy test manifest.

> Note: This documentation describes hands-on exercises performed in a local Kind Kubernetes lab running in GitHub Codespaces, not a production environment.
