# Kubernetes deployment (R4)

## Overview

The app (FastAPI) and its database (PostgreSQL) run in one namespace.

| File | Kind | Role |
|---|---|---|
| `deployment.yaml` | Deployment | 3 replicas of the API, rolling update, probes, resources |
| `service.yaml` | Service (ClusterIP) | stable address for the API (port 80 -> 8000) and metrics (9090) |
| `configmap.yaml` | ConfigMap | non-sensitive settings (DB host, port, name, log level...) |
| `secret.example.yaml` | Secret (template) | placeholder only, the real secret is never committed |
| `postgres.yaml` | StatefulSet + Service | database with a 1Gi persistent volume |
| `hpa.yaml` | HorizontalPodAutoscaler | scales the API from 2 to 6 pods on CPU |

## Deploy

```bash
kubectl create namespace dev

# real secret, created outside git
kubectl create secret generic myapp-secret -n dev \
  --from-literal=DATABASE__USERNAME=app_user \
  --from-literal=DATABASE__PASSWORD="$(openssl rand -hex 16)" \
  --from-literal=SECURITY__JWT_SECRET_KEY="$(openssl rand -hex 32)"
```

Apply the files one by one (do not apply `secret.example.yaml`):

```bash
kubectl apply -f k8s/configmap.yaml -f k8s/postgres.yaml \
  -f k8s/deployment.yaml -f k8s/service.yaml -f k8s/hpa.yaml -n dev
k8s/install-metrics-server.sh
```

Reach the API locally: `kubectl port-forward svc/myapp 8080:80 -n dev`.

To scale it up, run `k8s/loadtest.sh` while that port-forward is open, and watch `kubectl get hpa -n dev -w`. `/load` burns CPU on purpose. The HPA adds pods above 50 % of the CPU request and stays between 2 and 6.

## Design choices

- **Probes**: liveness uses `/probe/live` (no database access, so a database
  outage does not restart every pod); readiness uses `/probe/health` (checks the
  database, so a pod that cannot serve is removed from the Service). Both send
  `Host: localhost` because the app rejects unknown hosts (TrustedHost).
- **Resources**: requests reserve capacity for scheduling, limits cap usage
  (a pod above its memory limit is OOMKilled).
- **Rolling update**: `maxUnavailable: 0` and `maxSurge: 1`. A new pod must be
  Ready before an old one is removed, so a broken image never replaces healthy
  pods.
- **Secrets**: credentials live only in the cluster Secret, shared by the API
  and PostgreSQL. A Secret is base64-encoded, not encrypted: for production use
  Sealed Secrets, SOPS or Vault.
- **Database**: one PostgreSQL replica in a StatefulSet. No replication or backup
  (known limitation).

## Traceability

- Images are tagged with the commit SHA (never `latest`), so a running pod can
  be traced back to a commit and its pipeline run.
- Every change creates a new ReplicaSet, kept in the rollout history:

```bash
kubectl rollout history deployment/myapp -n dev
kubectl rollout undo deployment/myapp -n dev
```

- The pipeline records why a revision exists:

```bash
kubectl annotate deployment/myapp -n dev \
  kubernetes.io/change-cause="deploy <commit-sha> (run <url>)" --overwrite
```

## Hybrid and multi-cloud

The manifests are declarative and use only standard Kubernetes objects, so the
same files can be applied to an on-premise cluster and to any cloud cluster.
Only the environment-specific parts change:

| Topic | On-premise | Cloud |
|---|---|---|
| Cluster creation | kubeadm / k3s on own servers | managed service (EKS, GKE, AKS) via Terraform |
| Load balancing | MetalLB or own load balancer | managed cloud load balancer |
| Storage class | local or Ceph volumes | cloud block disks |
| Database | the StatefulSet | possibly a managed database |
| Registry access | internal registry or mirror | cloud registry |
| Secrets | Sealed Secrets / Vault | cloud secret manager |

To avoid duplicating files, differences would be isolated in per-target
overlays (Kustomize) or Helm values, while the base manifests stay identical.
The pipeline deploys to a target by selecting its kubeconfig context.