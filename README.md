# DevOps Todo App - Semester Project

A one-page Todo application (3 tiers) with a complete DevOps setup on AWS:
Git/GitHub, Docker, Kubernetes, Terraform, Ansible, Jenkins, Selenium,
Prometheus, Grafana, SonarQube and Trivy.

## Architecture

```mermaid
flowchart LR
  Dev[Developer] -->|git push| GH[GitHub]
  GH -->|webhook| J

  subgraph CI["EC2 #1 - CI server (existing)"]
    J[Jenkins]
    S[SonarQube]
    T[Trivy / Selenium containers]
  end

  J --> S
  J --> T
  J -->|push images| DH[Docker Hub]
  J -->|ansible deploy| K

  subgraph TF["Created by Terraform: VPC, subnet, SG, EC2, Elastic IP"]
    subgraph K["EC2 #2 - App server (set up by Ansible), minikube"]
      subgraph NS1["namespace: todo"]
        FE[Frontend - nginx]
        BE[Backend - Flask]
        DB[(PostgreSQL + PVC)]
      end
      subgraph NS2["namespace: monitoring"]
        P[Prometheus]
        G[Grafana]
      end
    end
  end

  FE --> BE --> DB
  P -. scrapes /metrics .-> BE
  G --> P
  User[User] --> FE
```

| Tier | Technology | Container |
|---|---|---|
| Presentation | HTML/CSS/JS served by nginx | `todo-frontend` |
| Application | Python Flask + Gunicorn (REST API + `/metrics`) | `todo-backend` |
| Data | PostgreSQL 16 (persistent volume) | `postgres` |

## Repository layout

| Path | Purpose |
|---|---|
| `backend/`, `frontend/` | Application code + Dockerfiles |
| `docker-compose.yml` | Runs all three tiers together |
| `k8s/` | Namespace, ConfigMap, Secret, PVC, Deployments, Services, HPA |
| `terraform/` | VPC, subnet, security group, EC2, Elastic IP |
| `ansible/` | `site.yml` (server setup + monitoring), `deploy.yml` (app deploy) |
| `Jenkinsfile` | CI/CD pipeline |
| `tests/` | Selenium UI tests (run in a container) |
| `monitoring/` | ServiceMonitor + alert rules for Prometheus |
| `sonar-project.properties` | SonarQube settings |
| `docs/RUNBOOK.md` | Full step-by-step instructions |

## Pipeline stages

Checkout -> SonarQube scan (quality gate) -> Build images -> Trivy scan
(fails on CRITICAL) -> Selenium tests (fail = pipeline stops) -> Push to
Docker Hub -> Deploy to Kubernetes with Ansible.

Monitoring (Prometheus + Grafana) runs in its own `monitoring` namespace
and is installed by Ansible, not by the pipeline, so it keeps working
when the pipeline fails.

## Run locally with Docker Compose

```bash
docker compose up -d --build
# open http://<server-ip>:8081
docker compose down
```

## Full setup

See [docs/RUNBOOK.md](docs/RUNBOOK.md).

## Note

Passwords in `k8s/01-config.yaml` and `docker-compose.yml` are lab values.
A production setup would keep them in a secret manager.

