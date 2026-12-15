# Observability (R6)

Metrics, dashboard, alerts, SLOs and centralized logs of the API.

```text
 myapp pods ── scrape :9090/metrics ──► Prometheus ── alerts ──► Alertmanager
     │                                      ▲
     │ JSON logs on stdout                  │ PromQL
     ▼                                      │
   Alloy ── push ──► Loki ◄── LogQL ──── Grafana (dashboard "myapp - overview")
```

| Component | Chart (pinned in `install.sh`) | Role |
|---|---|---|
| Prometheus, Alertmanager, Grafana, kube-state-metrics | `prometheus-community/kube-prometheus-stack` 96.2.2 | metrics, alert rules, dashboards |
| Loki | `grafana-community/loki` 22.1.1 (Monolithic, filesystem) | log storage, 7 days retention |
| Alloy | `grafana/alloy` 1.17.0 | reads the logs of every pod and pushes them to Loki (replaces Promtail, end of life since March 2026) |

Everything runs in the `monitoring` namespace and watches the API in any namespace (`dev`, `main`, `preview-<n>`).

## Files

| File | Content |
|---|---|
| `install.sh` | installs or removes the whole stack (`install.sh uninstall`) |
| `values/*.yaml` | Helm values of the three charts, sized for a kind cluster |
| `servicemonitor.yaml` | Prometheus scrapes the `metrics` port of the `myapp` Service every 15 s |
| `rules/myapp.yaml` | SLI recording rules and the alerts (PrometheusRule) |
| `dashboards/myapp-overview.json` | Grafana dashboard, loaded through a labelled ConfigMap |
| `kustomization.yaml` | applies the three items above (`kubectl apply -k monitoring/`) |
| `tests/myapp-rules.test.yaml` | `promtool` unit tests of the alerts, run by the `monitoring` CI job |
| `loadgen.sh` | steady traffic for the demo |

## Install

The application must be deployed first (see `k8s/README.md`).

```bash
export KUBECONFIG="$(terraform -chdir=infra output -raw kubeconfig_path)"
monitoring/install.sh
```

The script prints how to reach Grafana, Prometheus and Alertmanager. Grafana has no default password: the chart generates one in the `kps-grafana` Secret.

```bash
kubectl -n monitoring port-forward svc/kps-grafana 3000:80
kubectl -n monitoring get secret kps-grafana -o jsonpath='{.data.admin-password}' | base64 -d; echo
```

To send traffic: `kubectl -n dev port-forward svc/myapp 8080:80` then `monitoring/loadgen.sh`.

Remove everything with `monitoring/install.sh uninstall`.

## What the API exposes

Metrics are served by `prometheus_client` on port 9090 (`PROMETHEUS__ENABLED=true`, set in `k8s/configmap.yaml`). Kubernetes probes (`/live`, `/health`, `/probe/*`) are left out of request metrics and logs, so they do not hide real traffic.

| Metric | Type | Labels |
|---|---|---|
| `org_app_http_requests_total` | counter | `method`, `route` (template such as `/auth/me`, or `unmatched`), `status` |
| `org_app_http_request_duration_seconds` | histogram | `method`, `route` |
| `org_app_http_requests_in_progress` | gauge | |
| `org_app_database_up` | gauge | 1 if the last readiness check reached PostgreSQL |

Logs are one JSON object per line on stdout, for example:

```json
{"timestamp": "2026-12-15T21:21:13.217+00:00", "level": "INFO", "logger": "app.request", "message": "request", "method": "GET", "route": "/auth/me", "path": "/auth/me", "status": 401, "duration_ms": 0.64}
{"timestamp": "2026-12-15T21:21:14.416+00:00", "level": "ERROR", "logger": "app.probe.views", "message": "health check failed", "check": "database", "error": "ConnectionRefusedError"}
```

## SLOs

| SLO | SLI | Objective | Window | Error budget |
|---|---|---|---|---|
| Availability | requests that do not end in a 5xx / all requests (probes excluded) | 99 % | rolling 30 days | 1 % of requests, about 7 h 12 min of full outage |
| Latency | requests served in less than 300 ms / all requests | 95 % | rolling 30 days | 5 % of requests |

The dashboard shows the 30-day availability, the remaining error budget and the latency SLI. Only the availability SLO pages someone (burn-rate alerts below); a latency breach raises a warning.

Known blind spot: when no pod is ready the Service has no endpoint, so failed requests never reach the app metrics. `MyappUnavailable` covers that case from Kubernetes.

## Alerts

All alerts are symptom-based (what users experience). Each one links to a section of `docs/runbook.md`.

| Alert | Severity | Condition | Why |
|---|---|---|---|
| `MyappErrorBudgetFastBurn` | critical | error ratio > 14.4 % over 1 h **and** over 5 min, for 2 min | 2 % of the monthly budget burnt in one hour; the 5 min window makes it stop soon after recovery |
| `MyappErrorBudgetSlowBurn` | warning | error ratio > 6 % over 6 h **and** over 30 min, for 15 min | 5 % of the budget burnt in 6 hours |
| `MyappHighLatency` | warning | p95 latency > 300 ms for 10 min | latency SLO at risk |
| `MyappUnavailable` | critical | no available replica of the Deployment for 1 min | the API is down for everyone |
| `MyappDatabaseUnreachable` | critical | every pod's health check fails to query PostgreSQL for 1 min | main dependency down; speeds up diagnosis |

Thresholds follow the multi-window, multi-burn-rate method of the Google SRE workbook. The rules are tested with `promtool test rules` in the CI (`tests/myapp-rules.test.yaml`). Firing alerts appear in Prometheus (`/alerts`), Alertmanager and as red annotations on the dashboard. Sending them to Slack, Discord or email only needs a receiver in the Alertmanager config.

## Log queries (LogQL)

Run them in Grafana, *Explore* > *Loki*. Labels set by Alloy: `namespace`, `pod`, `container`, `app`, and `level` for the API.

```logql
# Every log line of the API in dev
{namespace="dev", app="myapp"}

# Errors only (cheap: level is a label)
{namespace="dev", app="myapp", level="ERROR"}

# Server errors with their route
{namespace="dev", app="myapp"} | json | message="request" and status >= 500

# Slow requests (over 300 ms), formatted
{namespace="dev", app="myapp"} | json | message="request" and duration_ms > 300
  | line_format "{{.status}} {{.method}} {{.route}} {{.duration_ms}}ms"

# Failed database health checks
{namespace="dev", app="myapp"} | json | message="health check failed"

# Requests per second by status code, computed from the logs
sum by (status) (rate({namespace="dev", app="myapp"} | json | message="request" [1m]))

# Top 5 routes by number of 5xx over the last hour
topk(5, sum by (route) (count_over_time({namespace="dev", app="myapp"} | json | status >= 500 [1h])))

# Migrations run by the entrypoint at pod start
{namespace="dev", app="myapp"} | json | logger=~"alembic.*"

# PostgreSQL logs
{namespace="dev", app="postgres"}
```

## Trying the alerts

With `loadgen.sh` running, stop the database:

```bash
kubectl -n dev scale statefulset/postgres --replicas=0
```

Within about a minute the readiness probes fail, `MyappDatabaseUnreachable` then `MyappUnavailable` fire, and the *Errors* log panel shows `health check failed`. Restore with `--replicas=1`. This is a good candidate for the R7 incident.

## Limits

- Loki and Prometheus keep their data on the cluster volumes: destroying the kind cluster deletes them.
- One Loki and one Prometheus replica: no high availability for the monitoring itself.
- Alertmanager has no receiver configured: alerts are visible in the UIs but nobody is notified.
