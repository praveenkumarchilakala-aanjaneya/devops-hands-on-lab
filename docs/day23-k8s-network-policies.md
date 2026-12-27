# Day 23: Kubernetes NetworkPolicies and Pod-to-Pod Traffic Security

## Objective

Implement Kubernetes NetworkPolicies to control ingress and egress traffic between pods using a Kind Kubernetes cluster.

## Environment

- Kubernetes: v1.37.0
- Cluster: kind-devops-lab
- CNI: Kindnet
- Namespace: day23-network-policy
- Application: Nginx
- Test clients: BusyBox

## Concepts Practiced

1. Kubernetes pod networking
2. NetworkPolicy enforcement
3. Default-deny ingress
4. Selective ingress using pod labels
5. Default-deny egress
6. Selective DNS egress
7. Service and Pod IP connectivity testing

## Test Workloads

| Workload | Label | Purpose |
|---|---|---|
| web-server | app=web-server | Nginx HTTP server |
| allowed-client | role=allowed | Authorized client |
| blocked-client | role=blocked | Restricted client |

## Step 1: Create Namespace

```bash
kubectl create namespace day23-network-policy