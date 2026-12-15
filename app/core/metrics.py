import prometheus_client

NAMESPACE = "org"
SUBSYSTEM = "app"

APP_STARTED = prometheus_client.Counter(
    "app_started_total",
    "FastAPI application start count",
    labelnames=(),
    namespace=NAMESPACE,
    subsystem=SUBSYSTEM,
)

APP_STOPPED = prometheus_client.Counter(
    "app_stopped",
    "FastAPI application stop count",
    labelnames=(),
    namespace=NAMESPACE,
    subsystem=SUBSYSTEM,
)

# Exposed as org_app_http_requests_total{method, route, status}.
# "route" is the route template (/auth/me), never the raw path, so the
# number of series stays bounded.
HTTP_REQUESTS = prometheus_client.Counter(
    "http_requests",
    "HTTP requests handled, by method, route template and status code",
    labelnames=("method", "route", "status"),
    namespace=NAMESPACE,
    subsystem=SUBSYSTEM,
)

# Exposed as org_app_http_request_duration_seconds_bucket{method, route, le}.
# Buckets surround the 300 ms latency objective (see monitoring/README.md).
HTTP_REQUEST_DURATION = prometheus_client.Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds, by method and route template",
    labelnames=("method", "route"),
    namespace=NAMESPACE,
    subsystem=SUBSYSTEM,
    buckets=(0.01, 0.025, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0, 2.5, 5.0),
)

HTTP_REQUESTS_IN_PROGRESS = prometheus_client.Gauge(
    "http_requests_in_progress",
    "HTTP requests currently being handled",
    namespace=NAMESPACE,
    subsystem=SUBSYSTEM,
)

DATABASE_UP = prometheus_client.Gauge(
    "database_up",
    "1 if the last health check reached the database, 0 otherwise",
    namespace=NAMESPACE,
    subsystem=SUBSYSTEM,
)
