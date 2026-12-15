# Incident timeline (UTC)

Incident of 2026-12-15 on the `dev` namespace of the `kind-project` cluster. Times come from command timestamps, Loki and Prometheus.

This was a fault injection exercise run by a single operator with an AI assistant, who held the four roles (Incident Commander, Technical Lead, Communications Lead, Scribe). The fault was therefore known in advance.

| Time | Event | Role |
|------|-------|------|
| 22:29:32 | Fault injected: memory limit of the `postgres` StatefulSet set to 16Mi. PostgreSQL shuts down to be recreated, first HTTP 500 | Injection |
| 22:29:34 | First `health check failed` log (`ConnectionRefusedError`) | Scribe |
| 22:29:54 | `MyappDatabaseUnreachable` and `MyappUnavailable` pending | Scribe |
| 22:30:57 | Both alerts firing (**detection**) | Incident Commander |
| 22:31:08 | Diagnosis: pods, events, logs, rollout history. `postgres-0` is `OOMKilled` | Technical Lead |
| 22:31:20 | Mitigation 1: `kubectl rollout undo statefulset/postgres` | Technical Lead |
| 22:32:20 | Rollback insufficient: template back to 512Mi, `postgres-0` still has the 16Mi limit | Technical Lead |
| 22:32:26 | Mitigation 2: `kubectl delete pod postgres-0` (data kept on the volume) | Incident Commander |
| 22:32:33 | PostgreSQL Ready | Technical Lead |
| 22:32:36 | The 3 API pods are Ready, service restored | Technical Lead |
| 22:32:56 | Alerts resolved, `/probe/health` returns 200, **all-clear** | Incident Commander |
| after | `kubectl diff -f k8s/postgres.yaml` is empty: the cluster matches the repository | Technical Lead |

## Delays

| Measure | Value |
|---|---|
| Detection (fault to firing alert) | 85 s |
| Mitigation (detection to service restored) | 99 s |
| Total (fault to all-clear) | 3 min 24 s |

## Status messages (written for the exercise, not sent)

- 22:31 "The dev API is unavailable: the database does not start. Investigating."
- 22:33 "Service restored at 22:32:36, alerts resolved. A postmortem will follow."

## Evidence

- Alert: [screenshots/incident-alerts-firing.png](screenshots/incident-alerts-firing.png)
- Diagnostic logs: [incident-logs.md](incident-logs.md)
- Return to normal: [screenshots/incident-alerts-resolved.png](screenshots/incident-alerts-resolved.png), [screenshots/incident-recovery-graphs.png](screenshots/incident-recovery-graphs.png)
