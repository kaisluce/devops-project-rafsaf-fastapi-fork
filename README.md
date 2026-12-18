# devops-project

**Demo video:** [Watch the demo on YouTube](https://youtu.be/_Pzi8AvMeUg)

FastAPI API and a PostgreSQL database.

Work lands on `dev` through a pull request. `main` is updated from `dev` the same way.

```bash
git clone https://github.com/kaisluce/devops-project-rafsaf-fastapi-fork.git
cd devops-project-rafsaf-fastapi-fork
git checkout dev
```

## Architecture

```mermaid
flowchart LR
  ci[GitHub Actions] --> ghcr[GHCR image]
  ci --> tf[Terraform]
  tf --> kind[kind cluster]
  ghcr --> api[API]
  kind --> api
  api --> pg[(PostgreSQL)]
  api --> prom[Prometheus]
  api --> loki[Loki]
  prom --> grafana[Grafana]
  loki --> grafana
```

GitHub Actions builds the image and pushes it to GHCR, tagged with the commit SHA, for `linux/amd64` and `linux/arm64`. Terraform in `infra/` creates a local kind cluster, a namespace and the Secret. `k8s/` runs the API (3 replicas) and PostgreSQL. `monitoring/` scrapes the metrics and collects the JSON logs. The same manifests on a cloud cluster are described in `k8s/README.md`.

## Prerequisites

Docker has to be running. Also install uv (it fetches Python 3.15), Terraform `>= 1.5` and kubectl.

`.env` and `infra/terraform.tfstate` are gitignored. The state file holds the generated passwords.

## Run locally

```bash
cp .env.example .env
make up
```

The API listens on http://localhost:8000. Docs are on `/`.

- http://localhost:8000/live
- http://localhost:8000/health
- http://127.0.0.1:9090/metrics

`make down` stops PostgreSQL. `make test` runs the tests.

## Deploy

A push to `dev` or `main` deploys. To do it yourself:

```bash
cd infra
terraform init
terraform apply
cd ..

export KUBECONFIG="$(terraform -chdir=infra output -raw kubeconfig_path)"
NS="$(terraform -chdir=infra output -raw namespace)"

kubectl apply -n "$NS" -f k8s/configmap.yaml -f k8s/postgres.yaml
kubectl rollout status -n "$NS" statefulset/postgres --timeout=180s
kubectl apply -n "$NS" -f k8s/deployment.yaml -f k8s/service.yaml -f k8s/hpa.yaml
k8s/install-metrics-server.sh
kubectl rollout status -n "$NS" deployment/myapp --timeout=300s
```

The HPA keeps between 2 and 6 API pods. To watch it grow: `kubectl port-forward -n "$NS" svc/myapp 8080:80` then `k8s/loadtest.sh`, and `kubectl get hpa -n "$NS" -w`.

Do not apply `k8s/secret.example.yaml`. Terraform creates `myapp-secret`. The image in the Deployment is `ghcr.io/kaisluce/devops-project-rafsaf-fastapi-fork:<commit SHA>`. The pipeline replaces that tag with the SHA it just built.

```bash
kubectl port-forward -n "$NS" svc/myapp 8080:80
curl -fsS http://localhost:8080/health
kubectl rollout history -n "$NS" deployment/myapp
```

Then install Prometheus, Grafana, Loki and the alerts:

```bash
monitoring/install.sh
```

Log queries and the SLO are in `monitoring/README.md`. What to do when it breaks is in `docs/runbook.md`.

A pull request that changes `infra/` or `k8s/` starts a `preview-<number>` namespace, checks `/probe/health`, and deletes it at the end of the job.

## Destroy

```bash
export KUBECONFIG="$(terraform -chdir=infra output -raw kubeconfig_path)"
monitoring/install.sh uninstall
terraform -chdir=infra destroy
```

`terraform destroy` removes the cluster. `make down` stops the local database.
