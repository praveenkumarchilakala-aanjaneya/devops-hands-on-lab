# RCA: Pytest Collection Failure (`ImportError`) During Console-to-FastAPI Migration

| **Metadata** | **Details** |
|---|---|
| **Date** | December 18, 2026 |
| **Repository** | `devops-hands-on-lab` |
| **Component** | CI Test Suite (`pytest` / `tests/test_main.py`) |
| **Severity** | High (Blocks CI/CD pipeline execution during test collection) |
| **Status** | Resolved |

---

## 1. Executive Summary
During the Day 9 migration of `app/main.py` from a standalone console-based Python script to a FastAPI web service, the full test suite (`python -m pytest tests/ -v`) failed during the test collection phase with an `ImportError`. While the newly created API endpoint tests (`tests/test_api.py`) passed, legacy unit tests in `tests/test_main.py` attempted to import removed console functions (`get_application_version` and `main`). Updating `tests/test_main.py` to validate the new FastAPI application metadata resolved the failure and restored full green test coverage (7/7 tests passing).

---

## 2. Symptoms & Error Logs
* **Targeted API Test Execution (`python -m pytest tests/test_api.py -v`):**
  * **Result:** `4 passed, 1 warning` (All HTTP endpoint tests succeeded).
* **Full Test Suite Execution (`python -m pytest tests/ -v`):**
  * **Result:** Failed during test collection before any tests in `test_main.py` could run.
  * **Error Output:**
    ```text
    ImportError: cannot import name 'get_application_version' from 'app.main'
    ```
  * **Secondary Warning Observed:**
    ```text
    StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead.
    ```

---

## 3. Root Cause Analysis
1. **Primary Cause (Breaking Interface Change Without Test Refactoring):**
   * `app/main.py` was refactored from a procedural CLI application exposing `get_application_version()` and `main()` into an ASGI web application exposing a FastAPI `app` instance and an `APP_VERSION` constant.
   * `tests/test_main.py` still contained `from app.main import get_application_version, main`, causing `pytest` to fail immediately when importing the module.
2. **Secondary Cause (Test Dependency Drift):**
   * The installed version of Starlette deprecated `httpx` in favor of `httpx2` for `TestClient` compatibility, generating a non-blocking deprecation warning during test runs.

---

## 4. Resolution Steps
### Step 1: Backup and Refactor Legacy Unit Tests
1. Preserved a local backup of the original console test suite (in addition to existing Git commit history):
   ```bash
   cp tests/test_main.py /tmp/day9-test-main-backup.py
   ```
2. Replaced the obsolete CLI function tests in `tests/test_main.py` with tests validating the FastAPI application's internal configuration and metadata (avoiding duplication with HTTP route tests in `tests/test_api.py`):
   ```python
   from app.main import APP_VERSION, app


   def test_application_version():
       assert APP_VERSION == "1.1.0"


   def test_application_title():
       assert app.title == "DevOps Hands-on Lab"


   def test_application_metadata_version():
       assert app.version == APP_VERSION
   ```

### Step 2: Address Deprecation Warning & Verify Full Suite
1. Installed `httpx2` as a development/test dependency (`python -m pip install httpx2`) and updated the dev dependencies file if applicable.
2. Executed the complete test suite:
   ```bash
   python -m pytest tests/ -v
   ```
3. **Verification Output:**
   ```text
   tests/test_api.py::test_home PASSED
   tests/test_api.py::test_health PASSED
   tests/test_api.py::test_version PASSED
   tests/test_api.py::test_invalid_endpoint PASSED
   tests/test_main.py::test_application_version PASSED
   tests/test_main.py::test_application_title PASSED
   tests/test_main.py::test_application_metadata_version PASSED
   ========================= 7 passed =========================
   ```

---

## 5. Preventive Measures & Production Takeaways
* **Co-evolve Tests with Application Interfaces:** Any pull request that alters public module exports, function signatures, or application entry points must include corresponding updates to unit tests in the same PR.
* **Separate Unit vs. Integration/API Test Responsibilities:** Keep application configuration/metadata assertions (`test_main.py`) decoupled from HTTP endpoint behavior tests (`test_api.py`) to prevent duplicate test maintenance and clarify failure signals.
* **Treat Warnings as Early Technical Debt:** Monitor CI logs for framework deprecation warnings (`StarletteDeprecationWarning`) and update development dependencies proactively before future upgrades turn warnings into breaking failures.
