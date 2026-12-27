# Day 22: Kubernetes Ingress Controller and HTTP Routing

## 1. Objective

Implement Kubernetes Ingress using an NGINX Ingress Controller
in a Kind cluster.

### Learning goals

- Understand Kubernetes Ingress architecture.
- Install an Ingress Controller.
- Configure host-based routing.
- Configure path-based routing.
- Implement URL rewriting.
- Validate HTTP routing using curl.
- Troubleshoot Ingress routing.
- Analyze Ingress Controller logs.

## 2. Environment

| Component | Configuration |
|---|---|
| Development environment | GitHub Codespaces |
| Kubernetes distribution | Kind |
| Cluster name | devops-lab |
| Kubernetes version | v1.37.0 |
| Namespace | devops-lab |
| Ingress Controller | ingress-nginx v1.14.0 |
| FastAPI Service | fastapi-service:8000 |
| Nginx Service | nginx-service:80 |
| Feature branch | feature/day22-k8s-ingress |

## 3. Kubernetes Ingress Architecture

Ingress manages HTTP and HTTPS routing to Kubernetes Services.

Request flow:

Client
  |
  v
Ingress Controller
  |
  v
Ingress Rules
  |
  +---- FastAPI Service (8000)
  |
  +---- Nginx Service (80)
           |
           v
       Backend Pods

### Kubernetes Service vs Ingress

A Kubernetes Service exposes a stable network endpoint
for a group of Pods.

An Ingress defines HTTP routing rules based on hostnames
and URL paths.

An Ingress Controller implements these routing rules.

## 4. Restore Kind Cluster

Started the existing Kind control-plane container:

```bash
docker start devops-lab-control-plane
```

Restored the Kubernetes configuration:

```bash
kind export kubeconfig --name devops-lab
```

Verified cluster connectivity:

```bash
kubectl cluster-info
kubectl get nodes
kubectl get pods -A
```

Result:

- Kubernetes cluster accessible.
- Control-plane node Ready.
- FastAPI and Nginx deployments running.

## 5. Install NGINX Ingress Controller

Installed the controller using:

```bash
kubectl apply -f \
https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.14.0/deploy/static/provider/kind/deploy.yaml
```

Verified installation:

```bash
kubectl get pods -n ingress-nginx
kubectl get svc -n ingress-nginx
kubectl get ingressclass
```

Verified controller readiness:

```bash
kubectl wait \
  --namespace ingress-nginx \
  --for=condition=Ready pod \
  --selector=app.kubernetes.io/component=controller \
  --timeout=180s
```

Result:

```text
pod/ingress-nginx-controller-75d6dc8f6b-84756 