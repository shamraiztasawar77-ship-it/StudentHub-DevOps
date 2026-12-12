# StudentHub

StudentHub is a local student directory for Bahria University DevOps (SEN-429), Assignment No. 02, Fall 2026. Shamraiz Tasawar, enrollment 02-131232-112.

## Run locally

Use Python 3.12. From PowerShell in the project directory:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m flask --app app:create_app run --host 127.0.0.1
```

Open http://127.0.0.1:5000. Use fictional student data. The overview lists and filters students, shows directory totals, and links to registration, editing, and deletion. Version 2.0 can export the filtered directory as CSV. The default database is `instance/students.sqlite3` and the health endpoint is `/health`.

Run validation from the project root:

```powershell
.\.venv\Scripts\python.exe -m compileall -q app.py tests
.\.venv\Scripts\python.exe -m ruff check app.py tests
.\.venv\Scripts\python.exe -m pytest -v
```

Tests use a separate SQLite database per case. See the checks in [tests/test_app.py](tests/test_app.py). The GitHub Actions workflow uses Python 3.12 and builds and smoke-tests the Docker image.

## Git and GitHub workflow

Install Git and sign in with GitHub CLI before starting source-control verification. Inspect `git status --short` before each commit and stage only related files. Keep the supplied PDFs and student data out of the repository. Create commits for logical development changes and retain the original commit timestamps.

```powershell
git --version
git init -b main
git status --short
gh auth status
```

After the first commit, create `development`. Branch future feature changes from `development` and push both branches. Once signed in, create a private repository and push main with `gh repo create StudentHub --private --source . --remote origin --push`. Push development and the feature branch, open a pull request with development as the base, and wait for CI before merging. Then open a development-to-main pull request and confirm the checks before merging. Log the actual remote repository, PR and Actions run URLs in the evidence index. Capture `git log --graph --all --oneline`, `git branch -avv`, and `git status --short` once branches are synchronized.

## Docker and release upgrade

Docker Desktop must be running with Linux containers enabled. The Compose project exposes port 8000 on loopback and stores SQLite in the `studenthub_student_data` named volume.

```powershell
docker version
docker compose version
docker run --rm hello-world
$env:STUDENTHUB_RELEASE = '1.0'
docker compose config
docker compose up -d --build --wait
docker compose ps
Invoke-RestMethod http://127.0.0.1:8000/health
```

Open http://127.0.0.1:8000 and capture add, view, edit, and delete using fictional records. Leave one record in the directory for the persistence check. Then run:

```powershell
docker compose up -d --force-recreate --wait
docker compose ps
$env:STUDENTHUB_RELEASE = '2.0'
docker compose up -d --build --wait
docker compose ps
Invoke-RestMethod http://127.0.0.1:8000/health
```

Confirm the record after both recreations and use **Export CSV** to verify the new feature. Compose uses a release setting to reproduce the 1.0 interface from the current source. Capture source-level release history separately with Git. To stop the app and keep the database, run `docker compose down`.

## Terraform

With Docker Desktop running, use the Terraform working directory dedicated to this assignment. Windows uses the Docker named pipe by default. On Linux, set `TF_VAR_docker_host=unix:///var/run/docker.sock` for the session. The resources are prefixed `studenthub-assignment-tf` and use loopback port 8001.

```powershell
terraform -chdir=terraform init
terraform -chdir=terraform fmt -check
terraform -chdir=terraform validate
terraform -chdir=terraform plan -out=studenthub.tfplan
terraform -chdir=terraform apply studenthub.tfplan
terraform -chdir=terraform output
Invoke-RestMethod http://127.0.0.1:8001/health
terraform -chdir=terraform plan -detailed-exitcode
terraform -chdir=terraform state list
terraform -chdir=terraform plan -destroy -out=studenthub-destroy.tfplan
```

Verify the state and destroy plan contain only this assignment's Terraform resources. Execute the required destroy command from the same dedicated state and review the interactive plan before approving:

```powershell
terraform -chdir=terraform destroy
terraform -chdir=terraform state list
docker ps -a --filter name=studenthub-assignment-tf
docker network ls --filter name=studenthub-assignment-tf
docker volume ls --filter name=studenthub-assignment-tf
```

## Ansible

Run these commands from the project root in WSL Ubuntu 24.04 with Ansible installed. The playbook provisions a venv and a copy of the app under `~/studenthub-assignment`.

```bash
ansible --version
ansible -i ansible/inventory.ini studenthub -m ping
ansible-playbook -i ansible/inventory.ini ansible/playbook.yml --syntax-check
ansible-playbook -i ansible/inventory.ini ansible/playbook.yml --ask-become-pass
ansible-playbook -i ansible/inventory.ini ansible/playbook.yml --ask-become-pass
ls -la ~/studenthub-assignment/{app,config,data}
```

Compare both recaps and verify `changed=0`, `failed=0`, and `unreachable=0` on the second run. The playbook probes the application using its configured SQLite path. To run the configured copy:

```bash
cd ~/studenthub-assignment/app
source ../config/studenthub.env
../.venv/bin/python -m flask --app app:create_app run --host 127.0.0.1
```

## Submission evidence

See the [evidence index](evidence/evidence-index.md), [compliance checklist](COMPLIANCE.md), and [report draft](report/assignment-report.md). GitHub URLs, deployment results, and additional screenshots are recorded after the corresponding operations run.
