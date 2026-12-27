# Day 24: Kubernetes RBAC and Least-Privilege Access Control

## Objective

Implement namespace-scoped Kubernetes RBAC using
ServiceAccounts, Roles, and RoleBindings.

## Environment

- GitHub Codespaces
- Kind Kubernetes cluster
- Kubernetes v1.37.0
- Namespace: devops-lab
- Application: FastAPI

## Resources Created

### ServiceAccount

Name: fastapi-readonly-sa

Purpose:
Provide a dedicated Kubernetes identity with
automatic token mounting disabled.

### Role

Name: fastapi-pod-reader

Allowed permissions:

- Get pods
- List pods
- Watch pods
- Get pod logs

### RoleBinding

Name: fastapi-pod-reader-binding

Associates the ServiceAccount with the
namespace-scoped Role.

## RBAC Validation

| Operation | Result |
|---|---|
| List pods | Allowed |
| Read pod logs | Allowed |
| Delete pods | Denied |
| Create deployments | Denied |
| Get Secrets | Denied |
| List pods in default namespace | Denied |
| Actual pod listing | Successful |
| Actual Secrets listing | Forbidden |

## Security Controls

1. Dedicated ServiceAccount identity.
2. Namespace-scoped Role.
3. Least-privilege permissions.
4. No pod deletion permissions.
5. No deployment creation permissions.
6. No Secrets access.
7. Automatic ServiceAccount token mounting disabled.

## Troubleshooting and Observations

### Forbidden Error

When attempting to list Secrets using the
ServiceAccount identity, Kubernetes returned:

Error from server (Forbidden)

This was expected because the Role does not
grant permission to list Secrets.

### Key Learning

Kubernetes RBAC controls API authorization.

Roles define permissions.

RoleBindings associate permissions with identities.

Least privilege ensures identities receive only
the permissions necessary for their responsibilities.

## Outcome

Successfully implemented and validated
namespace-scoped Kubernetes RBAC.

Allowed operations succeeded.

Unauthorized operations were denied.
