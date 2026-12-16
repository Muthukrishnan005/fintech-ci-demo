# Fintech CI Demo

A simple **Continuous Integration (CI) pipeline** built with **GitHub Actions**. On every push to `main` it tests a small Python service, builds it into an application artifact, builds a Docker image, tests the container, and pushes the image to **Docker Hub**.

## Objective

Demonstrate the core CI workflow used by engineering teams:

> **application build → Docker build → Docker push**, with automated tests acting as a quality gate, so that a broken build is never published.

The application is a simulated fintech transaction service with dummy data. It has no database, no payment integration and no authentication, because its only purpose is to demonstrate the pipeline.

## Technologies

| Tool | Purpose |
|---|---|
| Python 3.12, Flask | Application and REST endpoints |
| Gunicorn | Production web server inside the container |
| pytest | Automated tests |
| `build` + `pyproject.toml` | Packages the app into a wheel (`.whl`) artifact |
| Docker | Packages the artifact and Python runtime into an image |
| GitHub Actions | Runs the CI pipeline |
| Docker Hub | Stores the published images |

## Architecture

```mermaid
flowchart LR
    Dev[Developer] -->|git push / pull request| GH[GitHub repository]
    GH -->|triggers| GA[GitHub Actions runner]
    subgraph GA[GitHub Actions runner - ubuntu-latest]
        T[Run tests] --> W[Build wheel artifact]
        W --> D[docker build]
        D --> C[Run container and check /health]
    end
    C -->|push to main only| DH[(Docker Hub<br/>latest + commit SHA)]
    DH -->|docker pull| User[Anyone running the image]
```

## Project structure

```
fintech-ci-demo/
├── .github/workflows/ci.yml   # CI pipeline
├── fintech_app/
│   ├── __init__.py
│   └── app.py                 # Flask application
├── tests/test_app.py          # Automated tests
├── Dockerfile                 # How the image is built
├── .dockerignore              # Files Docker is allowed to see (only the wheel)
├── .gitignore                 # Files Git must not commit
├── pyproject.toml             # Package metadata and dependencies
└── README.md
```

## API endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/` | Service name, version and status |
| GET | `/health` | Health check: `{"status": "UP"}` |
| GET | `/transactions/<id>` | Status of a dummy transaction (`TXN1001`, `TXN1002`, `TXN1003`) |
| POST | `/transactions/validate` | Validates `{"amount": 500, "currency": "INR"}`. Amount must be more than 0 and at most 100000; currency must be INR or USD |

## CI pipeline stages

Defined in [`.github/workflows/ci.yml`](.github/workflows/ci.yml): one job, with steps that run in order.

| # | Step | What happens |
|---|---|---|
| 1 | Checkout source code | Downloads the repository onto the runner |
| 2 | Set up Python | Installs Python 3.12 |
| 3 | Install dependencies | `pip install -e ".[dev]"` |
| 4 | Run automated tests | `python -m pytest -v`. **If a test fails, the pipeline stops here** |
| 5 | Build application artifact | `python -m build --wheel` creates `dist/fintech_app-1.0.0-py3-none-any.whl` |
| 6 | Build Docker image | `docker build` installs the wheel into a `python:3.12-slim` image |
| 7 | Run and test container | Starts the container and calls `/health` with `curl --fail` |
| 8 | Log in to Docker Hub | `docker login` using GitHub Secrets *(push to main only)* |
| 9 | Tag and push image | Pushes `:latest` and `:<commit SHA>` *(push to main only)* |

| Event | Steps 1–7 (test and build) | Steps 8–9 (publish) |
|---|---|---|
| Push to `main` | ✅ | ✅ |
| Pull request to `main` | ✅ | ⏭️ skipped |
| Any step fails | stops at the failing step | ❌ never runs |

## Run locally

Requires Python 3.10+ and Docker.

```bash
python3 -m venv .venv               # create a virtual environment
source .venv/bin/activate           # activate it
pip install -e ".[dev]"             # install the app and dev tools
python -m pytest -v                 # run tests
python -m fintech_app.app           # start the dev server on http://localhost:8000
```

Try it:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/transactions/TXN1001
curl -X POST http://localhost:8000/transactions/validate \
     -H "Content-Type: application/json" -d '{"amount": 500, "currency": "INR"}'
```

## Docker commands

The Dockerfile installs the **wheel**, so build the artifact first:

```bash
rm -rf dist && python -m build --wheel                       # 1. application build
docker build -t fintech-app:local .                          # 2. Docker build
docker run -d --name fintech -p 8000:8000 fintech-app:local  # 3. start a container
curl http://localhost:8000/health                            # 4. test it
docker logs fintech                                          # view logs
docker rm -f fintech                                         # stop and remove
```

## GitHub Actions configuration

The workflow needs two repository secrets:

| Secret | Value |
|---|---|
| `DOCKERHUB_USERNAME` | Your Docker Hub username |
| `DOCKERHUB_TOKEN` | A Docker Hub personal access token (Read & Write) |

Add them under **Settings → Secrets and variables → Actions → New repository secret**, or with the GitHub CLI:

```bash
gh secret set DOCKERHUB_USERNAME
gh secret set DOCKERHUB_TOKEN
```

Credentials are never written in `ci.yml`. GitHub encrypts secrets, hides them in logs, and does not pass them to workflows triggered by pull requests from forks.

## Docker Hub publishing

1. Create a public repository named `fintech-ci-demo` on [Docker Hub](https://hub.docker.com).
2. Create an access token: **Account settings → Personal access tokens → Generate new token** (Read & Write).
3. Save the username and token as GitHub Secrets (see above).
4. Push to `main`. The pipeline publishes:
   - `<username>/fintech-ci-demo:latest`, the newest build
   - `<username>/fintech-ci-demo:<commit-sha>`, a fixed version for that exact commit

Pull and run the published image:

```bash
docker pull <username>/fintech-ci-demo:latest
docker run -d -p 8000:8000 --platform linux/amd64 <username>/fintech-ci-demo:latest
curl http://localhost:8000/health
```

> The GitHub runner is x86-64, so the published image is `linux/amd64`. On Apple Silicon Macs, `--platform linux/amd64` runs it through emulation.

## Possible next steps

- Add continuous deployment (CD): after the push, deploy the SHA-tagged image to a server.
- Cache pip downloads to speed up the pipeline.
- Add linting (`ruff`) and image vulnerability scanning (`docker scout`).
