# Log extracts of the incident of 2026-12-15 (Loki, UTC)

## First failed health checks
query: {namespace="dev",app="myapp"} | json | message="health check failed"

{"timestamp": "2026-12-15T22:29:34.695+00:00", "level": "ERROR", "logger": "app.probe.views", "message": "health check failed", "check": "database", "error": "ConnectionRefusedError"}
{"timestamp": "2026-12-15T22:29:35.721+00:00", "level": "ERROR", "logger": "app.probe.views", "message": "health check failed", "check": "database", "error": "ConnectionRefusedError"}
{"timestamp": "2026-12-15T22:29:36.812+00:00", "level": "ERROR", "logger": "app.probe.views", "message": "health check failed", "check": "database", "error": "ConnectionRefusedError"}
{"timestamp": "2026-12-15T22:29:39.688+00:00", "level": "ERROR", "logger": "app.probe.views", "message": "health check failed", "check": "database", "error": "ConnectionRefusedError"}
{"timestamp": "2026-12-15T22:29:40.739+00:00", "level": "ERROR", "logger": "app.probe.views", "message": "health check failed", "check": "database", "error": "ConnectionRefusedError"}
{"timestamp": "2026-12-15T22:29:41.812+00:00", "level": "ERROR", "logger": "app.probe.views", "message": "health check failed", "check": "database", "error": "ConnectionRefusedError"}
{"timestamp": "2026-12-15T22:29:44.694+00:00", "level": "ERROR", "logger": "app.probe.views", "message": "health check failed", "check": "database", "error": "ConnectionRefusedError"}
{"timestamp": "2026-12-15T22:29:44.701+00:00", "level": "ERROR", "logger": "app.probe.views", "message": "health check failed", "check": "database", "error": "ConnectionRefusedError"}

## First server errors
query: {namespace="dev",app="myapp"} | json | message="request" and status>=500

{"timestamp": "2026-12-15T22:29:32.261+00:00", "level": "ERROR", "logger": "app.request", "message": "request", "method": "GET", "route": "/auth/me", "path": "/auth/me", "status": 500, "duration_ms": 12.91}
{"timestamp": "2026-12-15T22:29:32.303+00:00", "level": "ERROR", "logger": "app.request", "message": "request", "method": "GET", "route": "/auth/me", "path": "/auth/me", "status": 500, "duration_ms": 2.13}
{"timestamp": "2026-12-15T22:29:32.324+00:00", "level": "ERROR", "logger": "app.request", "message": "request", "method": "GET", "route": "/auth/me", "path": "/auth/me", "status": 500, "duration_ms": 1.72}
{"timestamp": "2026-12-15T22:29:32.346+00:00", "level": "ERROR", "logger": "app.request", "message": "request", "method": "GET", "route": "/auth/me", "path": "/auth/me", "status": 500, "duration_ms": 1.79}
{"timestamp": "2026-12-15T22:30:32.371+00:00", "level": "ERROR", "logger": "app.request", "message": "request", "method": "GET", "route": "/auth/me", "path": "/auth/me", "status": 500, "duration_ms": 60004.73}
{"timestamp": "2026-12-15T22:30:32.428+00:00", "level": "ERROR", "logger": "app.request", "message": "request", "method": "GET", "route": "/auth/me", "path": "/auth/me", "status": 500, "duration_ms": 4.65}
{"timestamp": "2026-12-15T22:30:32.468+00:00", "level": "ERROR", "logger": "app.request", "message": "request", "method": "GET", "route": "/auth/me", "path": "/auth/me", "status": 500, "duration_ms": 2.03}
{"timestamp": "2026-12-15T22:30:32.489+00:00", "level": "ERROR", "logger": "app.request", "message": "request", "method": "GET", "route": "/auth/me", "path": "/auth/me", "status": 500, "duration_ms": 2.03}

## PostgreSQL
query: {namespace="dev",app="postgres"}

2026-12-15 22:29:32.244 UTC [1] LOG:  received fast shutdown request
2026-12-15 22:29:32.248 UTC [1] LOG:  aborting any active transactions
2026-12-15 22:29:32.249 UTC [21559] FATAL:  terminating connection due to administrator command
2026-12-15 22:29:32.249 UTC [22121] FATAL:  terminating connection due to administrator command
2026-12-15 22:29:32.250 UTC [22086] FATAL:  terminating connection due to administrator command
2026-12-15 22:29:32.250 UTC [22104] FATAL:  terminating connection due to administrator command
2026-12-15 22:29:32.252 UTC [1] LOG:  background worker "logical replication launcher" (PID 82) exited with exit code 1
2026-12-15 22:29:32.257 UTC [77] LOG:  shutting down
2026-12-15 22:29:32.258 UTC [77] LOG:  checkpoint starting: shutdown immediate
2026-12-15 22:29:32.260 UTC [22362] FATAL:  the database system is shutting down
2026-12-15 22:29:32.264 UTC [77] LOG:  checkpoint complete: wrote 5 buffers (0.0%), wrote 1 SLRU buffers; 0 WAL file(s) added, 0 removed, 0 recycled; write=0.001 s, sync=0.002 s, total=0.007 s; sync files=6, longest=0.001 s, average=0.001 s; distance=3 kB, estimate=237 kB; lsn=0/1C77290, redo lsn=0/1C77290
2026-12-15 22:29:32.271 UTC [1] LOG:  database system is shut down

PostgreSQL Database directory appears to contain a database; Skipping initialization


PostgreSQL Database directory appears to contain a database; Skipping initialization


PostgreSQL Database directory appears to contain a database; Skipping initialization


PostgreSQL Database directory appears to contain a database; Skipping initialization


