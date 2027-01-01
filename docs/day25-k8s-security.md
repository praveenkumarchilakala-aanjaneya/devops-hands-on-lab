# Day 25: Kubernetes Security Hardening

## Objectives

- Understand Kubernetes SecurityContext
- Implement non-root container execution
- Disable privilege escalation
- Drop Linux capabilities
- Configure read-only root filesystem
- Implement seccomp RuntimeDefault
- Enforce Restricted Pod Security Standards

## Environment

- GitHub Codespaces
- Docker
- Kind Kubernetes cluster
- Kubernetes v1.37.0
- Namespace: day25-security

## Pod Security Admission

Configured Restricted Pod Security Standards.

### Insecure Pod Test

The insecure Pod was rejected because it violated:

1. Privileged container restrictions
2. Privilege escalation restrictions
3. Linux capability restrictions
4. Non-root execution requirements
5. Seccomp requirements

Result: PASS

## Secure Pod Configuration

Security controls:

- runAsNonRoot: true
- runAsUser: 1000
- runAsGroup: 1000
- allowPrivilegeEscalation: false
- readOnlyRootFilesystem: true
- capabilities.drop: ALL
- seccompProfile: RuntimeDefault

## Validation

Record the actual command outputs for:

1. Non-root execution
2. Read-only filesystem
3. Linux capabilities
4. Seccomp filtering
5. Privilege escalation restrictions

## Key Learnings

Pod Security Admission validates Pod security requirements.

SecurityContext defines security settings for Pods
and containers.

Restricted Pod Security Standards provide stronger
workload security controls.
## Security Validation Results

### 1. Pod Security Admission

Namespace: day25-security

Policy: Restricted

Result: PASS

The insecure Pod was rejected because it violated
the Restricted Pod Security Standard.

### 2. Secure Pod Deployment

Pod: secure-pod

Image: busybox:1.36

Status: Running

Result: PASS

### 3. Non-Root Execution

Command:

kubectl exec -n day25-security secure-pod -- id

Output:

uid=1000 gid=1000 groups=1000

Result: PASS

### 4. Read-Only Root Filesystem

Command:

kubectl exec -n day25-security secure-pod -- \
  sh -c 'touch /testfile'

Output:

touch: /testfile: Read-only file system

Result: PASS

### 5. Linux Capabilities

Output:

CapEff: 0000000000000000

Result: PASS

### 6. Seccomp Filtering

Output:

Seccomp: 2
Seccomp_filters: 1

Result: PASS

### 7. Privilege Escalation Protection

Output:

NoNewPrivs: 1

Result: PASS

### Key Learnings

- SecurityContext controls Pod and container security.
- Restricted Pod Security Standards reject insecure workloads.
- Non-root execution reduces container privileges.
- Read-only root filesystems prevent unauthorized writes.
- Dropping Linux capabilities reduces attack surface.
- Seccomp restricts available system calls.
- Privilege escalation should be explicitly disabled.