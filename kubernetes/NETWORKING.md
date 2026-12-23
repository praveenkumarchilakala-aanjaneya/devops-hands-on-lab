# Day 15: Kubernetes Networking

## Environment

- Platform: GitHub Codespaces
- Cluster: kind-devops-lab
- Kubernetes: v1.37.0
- Namespace: devops-lab

## Applications

### FastAPI
- Service: fastapi-service
- Service type: ClusterIP
- Port: 8000
- Replicas: 2

### Nginx
- Service: nginx-service
- Service type: ClusterIP
- Port: 80
- Replicas: 2

## Completed Tests

- [x] Pod IP inspection
- [x] Service inspection
- [x] EndpointSlice verification
- [x] Short-name DNS resolution
- [x] Fully qualified DNS resolution
- [x] FastAPI HTTP connectivity
- [x] Nginx HTTP connectivity
- [x] Direct Pod-to-Pod HTTP connectivity
- [x] Local port forwarding
- [x] NodePort Service creation
- [x] NodePort HTTP connectivity

## NodePort

Service: fastapi-nodeport

Service port: 8000

Target port: 8000

NodePort: 30080

Verified response:

HTTP 200

{"status":"healthy"}

## Ingress

Created an example Ingress manifest for:

- api.devops.test
- web.devops.test

The configuration is intended for learning and validation.

An Ingress controller was not installed, so
actual Ingress routing was not tested.

## Gateway API

Gateway API CRDs and controller were not installed.

Gateway API architecture was reviewed conceptually.

## NetworkPolicy

NetworkPolicy enforcement was not demonstrated.

A compatible network-policy implementation must be
verified before relying on traffic restrictions.
