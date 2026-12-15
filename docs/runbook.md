# Runbook

All commands target the `dev` namespace of the `kind-project` cluster.

```bash
kubectl config use-context kind-project
NS=dev
```

## First checks

```bash
kubectl get pods,endpoints -n $NS
kubectl get events -n $NS --sort-by=.lastTimestamp | tail -20
kubectl logs -n $NS deployment/myapp --tail=100
```

Health check from a workstation:

```bash
kubectl port-forward -n $NS svc/myapp 8080:80
curl -i http://localhost:8080/probe/health   # in another terminal
```

## Database unreachable

Alert `MyappDatabaseUnreachable` (critical): every health check fails to query PostgreSQL.

**Symptoms**
- API pods are `0/1 Ready` without restarting: readiness checks the database, liveness does not
- The `myapp` Service has no endpoint, requests fail

**Diagnose**

```bash
kubectl get statefulset,pods,pvc -n $NS
kubectl describe pod -n $NS postgres-0
kubectl logs -n $NS postgres-0 --tail=50
```

**Mitigate and fix**

```bash
kubectl scale -n $NS statefulset/postgres --replicas=1   # if scaled down
kubectl delete pod -n $NS postgres-0                     # if stuck, the data stays on the volume
```

**If `postgres-0` is `OOMKilled` or a bad change was applied to the StatefulSet**

```bash
kubectl describe pod -n $NS postgres-0                   # look for OOMKilled
kubectl rollout undo -n $NS statefulset/postgres
kubectl delete pod -n $NS postgres-0                     # required: a pod that never became Ready is not replaced
kubectl diff -n $NS -f k8s/postgres.yaml                 # must be empty
```

**Verify:** `postgres-0` and the API pods are Ready, `/probe/health` returns 200.

**Reproduce:** `kubectl scale -n $NS statefulset/postgres --replicas=0`

## Failed rollout

**Symptoms**
- `kubectl rollout status` does not finish
- New pods in `ImagePullBackOff` or `CrashLoopBackOff`
- Old pods keep serving (`maxUnavailable: 0`)

**Diagnose**

```bash
kubectl rollout history -n $NS deployment/myapp
kubectl describe pod -n $NS <new-pod>
kubectl logs -n $NS <new-pod> --previous
```

**Mitigate**

```bash
kubectl rollout undo -n $NS deployment/myapp
kubectl rollout status -n $NS deployment/myapp
```

**Fix:** correct the code or the image tag through a pull request. `rollout undo` does not change the files in git.

**Verify:** all pods run the previous image and `/probe/health` returns 200.

**Reproduce:** `kubectl set image -n $NS deployment/myapp myapp=ghcr.io/kaisluce/devops-project-rafsaf-fastapi-fork:does-not-exist`

## Database authentication fails

**Cause:** `myapp-secret` was recreated while the volume still holds the old password. PostgreSQL only reads `POSTGRES_PASSWORD` when the volume is empty.

**Symptoms:** `password authentication failed` in the API logs.

**Fix:** set the database password to the value of the current Secret.

```bash
kubectl get secret -n $NS myapp-secret -o jsonpath='{.data.DATABASE__PASSWORD}' | base64 -d
kubectl exec -it -n $NS postgres-0 -- sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
# in psql: \password
kubectl rollout restart -n $NS deployment/myapp
```

Never paste the password in a ticket, a chat or a screenshot.

## API unavailable

Alert `MyappUnavailable` (critical): no replica is ready.

1. `kubectl get pods -n $NS`
2. Pods `Running` but `0/1`: see [Database unreachable](#database-unreachable).
3. Pods in `CrashLoopBackOff` or `ImagePullBackOff`: see [Failed rollout](#failed-rollout).

## High error rate

Alerts `MyappErrorBudgetFastBurn` (critical) and `MyappErrorBudgetSlowBurn` (warning).

1. In Grafana, *Explore* > *Loki*: `{namespace="dev", app="myapp"} | json | status >= 500`
2. If the errors started with a release: `kubectl rollout undo -n $NS deployment/myapp`
3. If the logs show `health check failed`: see [Database unreachable](#database-unreachable).

## High latency

Alert `MyappHighLatency` (warning): p95 above 300 ms.

1. Check CPU and memory: `kubectl top pods -n $NS` (needs metrics-server) or the Grafana dashboard.
2. Find slow routes: `{namespace="dev", app="myapp"} | json | duration_ms > 300`
3. Under load: `kubectl scale -n $NS deployment/myapp --replicas=5`, then update `deployment.yaml` if it must stay.
