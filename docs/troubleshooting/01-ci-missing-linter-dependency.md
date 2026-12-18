# Paste the full CI/CD Troubleshooting Case Study markdown here
CI/CD Troubleshooting Case Study: Resolving Missing Linter Dependency in GitHub Actions


1. Incident Summary

• Repository / Workflow: devops-hands-on-lab — python-ci.yml (python-build job)
• Trigger: Pull Request #5 (pr=5)
• Failed Run: Workflow #8 (Failed in 6s)
• Resolved Runs: Workflow #9 (Passed on PR) & Workflow #10 (Passed on main after merge in 24s)
• Impact: Blocked PR merge via automated CI quality gate until missing Python CLI dependencies were added to the runner environment.

2. Symptoms & Error Logs

During Workflow #8, the pipeline successfully checked out the source code, configured Python, installed base test dependencies, and passed initial unit tests. However, it failed at the Run Ruff Linting step with exit code 127:
text
> Run ruff check app/ tests/
/home/runner/work/_temp/62a8cfaa-9cdf-48be-bd10-913bc3b55a04.sh: line 1: ruff: command not found
Error: Process completed with exit code 127.
Use code with caution.
Because the job failed at linting, downstream quality and security gates (Run Unit Tests with Coverage, Run Bandit Security Scan, and Execute Python Application) were skipped.

3. Root Cause Analysis

1. Ephemeral Runner Environment: GitHub-hosted Ubuntu runners start with a clean Python environment on every workflow execution and do not pre-install third-party linters or SAST scanners.
2. Incomplete Dependency Declaration: The Install Test Dependencies step only installed core runtime/unit test packages (pytest) and omitted the CLI tools required by subsequent CI steps (ruff, pytest-cov, and bandit).

4. Resolution & Verification

1. Updated Workflow Dependencies: Updated the Install Test Dependencies step in .github/workflows/python-ci.yml (or requirements-dev.txt) to explicitly install ruff, pytest-cov, and bandit alongside pytest.
2. PR Validation (Workflow #9): Pushed the fix to the PR branch. All stages—unit tests, Ruff linting, pytest-cov coverage reporting, and Bandit SAST scanning—executed and passed.
3. Main Branch Verification (Workflow #10): Merged PR #5 into main and confirmed the full CI pipeline completed cleanly in 24 seconds.

5. Preventive Measures & Best Practices

• Centralize Dev Dependencies: Pin CI tool versions in a dedicated requirements-dev.txt file so local developer environments and GitHub Actions runners stay identical.
• Enable Pip Caching: Use cache: 'pip' inside actions/setup-python to keep workflow execution fast (~20–25s) as dependency lists grow.
• Shift-Left Local Checks: Run ruff check and bandit locally (or via pre-commit hooks) before pushing commits to catch issues prior to CI execution.

6. Interview Talking Points (STAR Summary)

• Situation: While building a DevSecOps CI pipeline in GitHub Actions for a Python service, PR #5 failed on Workflow #8 during the automated linting stage.
• Task: Diagnose the exit code 127 failure, restore the CI quality gates without bypassing security or coverage checks, and verify the fix across PR and main branches.
• Action: Analyzed the runner logs, identified that ruff (along with pytest-cov and bandit) was missing from the ephemeral runner's dependency installation step, and updated the workflow configuration to install all required quality/SAST packages deterministically.
• Result: Workflow #9 passed all quality gates on the PR, Workflow #10 succeeded in 24 seconds after merging to main, and the repository now enforces automated linting, test coverage, and static security checks on every change.
