# devops-hands-on-lab
Hands-on DevOps project using GitHub Actions, Docker, Kubernetes, Terraform and AWS

## Troubleshooting & CI Incident Logs
* **[CI Failure #8: Missing Ruff Dependency in GitHub Actions](docs/troubleshooting/01-ci-missing-linter-dependency.md)** — Diagnosed exit code `127` on ephemeral Ubuntu runners and added deterministic DevSecOps tool installation (`ruff`, `pytest-cov`, `bandit`).
