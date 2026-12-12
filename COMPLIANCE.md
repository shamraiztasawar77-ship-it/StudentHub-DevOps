# Assignment compliance checklist

This checklist tracks the seven tasks in the four-page SEN-429 assignment brief. Source files exist for the items marked drafted. Execution and screenshots are tracked in [the evidence index](evidence/evidence-index.md).

| Requirement | Implementation | Verification |
|---|---|---|
| Student add, list, update and delete | `app.py`, `templates/`, `static/app.css` | Flask client tests passed on Python 3.12.10. Live Compose create, retrieve, update and delete checks passed with fictional records. |
| Search, filtering, validation, statistics and health | `app.py`, `tests/test_app.py` | Search, filtering, validation and health tests passed. Browser evidence and statistics verification pending. |
| Git repository, main, development, feature branch, commits and merge | Local Git history and GitHub PRs | Local repository initialized on main. Authentication, commits and pull requests pending. |
| GitHub Actions checkout, Python setup, build and tests | `.github/workflows/ci.yml` | Workflow drafted. Remote run and URL pending. |
| At least ten automated tests and code-quality checks | `tests/test_app.py`, `requirements-dev.txt` | 22 Pytest cases passed and Ruff passed on Python 3.12.10. Evidence is under `evidence/03-automated-testing/`. |
| Dockerfile, image, container, port mapping, Compose and database persistence | `Dockerfile`, `.dockerignore`, `compose.yaml` | Both images built and both deployments reached healthy. A fictional record persisted across container recreation. |
| Terraform resources, variables and outputs | `terraform/` | Format check and provider init passed. Windows Application Control blocked the provider during validate. Plan, apply, output and destroy pending. |
| Ansible inventory, meaningful tasks and idempotency | `ansible/` | Ping and syntax passed. First playbook run passed with five changes. Second-run verification pending. |
| Browser-accessible Compose deployment, CRUD and upgrade | `compose.yaml`, `app.py`, `README.md` | Browser screenshots show both releases. The 2.0 filtered CSV contains the record created on 1.0. Release selection uses Compose configuration. |
| Editable sources, report, logs, screenshots and archive | `evidence/`, `report/`, project files | Initial evidence and draft in progress. Final submission requires the pending verifications. |
