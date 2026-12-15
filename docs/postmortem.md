# Postmortem: API outage caused by a PostgreSQL memory limit too low

**Date**: 2026-12-15  **Severity**: SEV2 (full outage of a non-production environment)  **Duration**: 3 min 24 s
**Authors**: kaisluce  **Status**: Complete

This incident was injected on purpose. See the [timeline](incident-timeline.md) for the conditions of the exercise.

## 1. Summary

At 22:29:32 UTC a memory limit of 16Mi was applied to the PostgreSQL StatefulSet of `dev`. PostgreSQL was killed for lack of memory in a loop and every API pod left the Service. Service was restored at 22:32:36 by rolling back the StatefulSet and deleting the stuck pod.

## 2. Impact

- **Users and services affected**: every user of the `dev` API. No real user: the traffic came from `monitoring/loadgen.sh`.
- **Duration**: about 3 minutes of unavailability.
- **Requests**: about 110 HTTP 500 errors, seen through a port-forward that bypasses the Service. Through the Service there was no ready endpoint, so requests could not connect and are not counted by the application metrics.
- **Error budget**: about 3 of the 432 minutes of the 30-day availability budget (0.7 %).
- **Data**: the volume was kept; no data loss observed.

## 3. Timeline (UTC)

| Time | Event |
|-------|-------|
| 22:29:32 | Fault begins |
| 22:30:57 | Alerts fire (detection) |
| 22:31:08 | Diagnosis begins |
| 22:31:20 | Rollback applied, not sufficient |
| 22:32:26 | Stuck pod deleted |
| 22:32:36 | Service restored |
| 22:32:56 | Verification and all-clear |

The repository already held the correct value (512Mi), so no manifest fix had to be deployed.

## 4. Root cause (5 Whys)

1. **Why was the API unavailable?** Every pod failed its readiness probe, which queries the database.
2. **Why was the database unreachable?** `postgres-0` was `OOMKilled` (exit code 137) in a loop.
3. **Why was it out of memory?** The StatefulSet was changed to a 16Mi limit.
4. **Why could this change reach the cluster?** It was applied with `kubectl`, outside git and the pipeline, and nothing checks such a change.
5. **Why does nothing check it?** Deployment to this cluster is manual and there is no rule, review or drift detection for direct changes.

**Systemic root cause**: the cluster accepts unreviewed changes to a critical resource, and the database has a single replica, so any such change takes effect immediately on the whole service.

## 5. Contributing factors

- PostgreSQL runs as a single replica.
- `rollout undo` restores the StatefulSet template but does not replace a pod that never became Ready. The runbook did not say so.
- No alert targets PostgreSQL itself. The PostgreSQL logs showed only a shutdown and restarts; the memory kill was visible in `kubectl describe pod`, not in Loki.
- Alertmanager has no receiver: the alert was seen because the operator was watching Prometheus.
- Rollout history has no change cause for the StatefulSet.

## 6. What went well

- Both alerts fired 85 seconds after the fault and pointed to the database.
- Liveness does not depend on the database: the API pods were not restarted and recovered within seconds.
- The data survived the pod deletion thanks to the persistent volume.
- Structured logs gave the first error to the second.

## 7. What went wrong

- The first mitigation did not work and cost about one minute.
- Nobody would have been notified outside a watched screen.
- The API answers 500, not 503, when a request cannot reach the database.

## 8. Corrective actions

Owners and deadlines are proposals to be confirmed by the team.

| Type | Action | Done when | Owner | Deadline | Priority |
|---|---|---|---|---|---|
| Response | Document the stuck StatefulSet case in the runbook | The procedure is in `runbook.md` | kaisluce | 2026-12-15 (done) | P1 |
| Detection | Configure an Alertmanager receiver | A test alert reaches the team in under 2 minutes | observability owner | 2026-12-18 | P1 |
| Detection | Add an alert on PostgreSQL restarts or `OOMKilled` | A `promtool` test passes and the alert fires within 2 minutes | observability owner | 2026-12-22 | P2 |
| Prevention | Change the cluster only through git; run `kubectl diff -f k8s/` to detect drift in the deploy procedure | The step is in `k8s/README.md` | kaisluce | 2026-12-18 | P2 |
| Prevention | Define backup of PostgreSQL | A restore has been tested once | kaisluce | 2026-12-22 | P3 |

## 9. Lessons learned

- Mitigate first: restoring the service did not require understanding why the value had changed.
- A rollback is not always enough. It does not recreate a stuck StatefulSet pod, and it would not restore data or undo a database migration.
- A rolling update protects a Deployment with several replicas, not a single database pod.
