# Records Prometheus metrics and one structured log line per HTTP request.

import functools
import logging
import re
import time
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from starlette.routing import Match, Route, compile_path

from app.core import metrics

logger = logging.getLogger("app.request")

# Kubernetes probes run every few seconds on every pod: keeping them out of
# the metrics and logs stops them from hiding real traffic in error rates.
EXCLUDED_ROUTES = frozenset({"/probe/live", "/probe/health", "/live", "/health"})

UNMATCHED_ROUTE = "unmatched"
SERVER_ERROR = 500


@functools.cache
def _route_patterns(app: FastAPI) -> tuple[tuple[re.Pattern[str], str], ...]:
    # Since FastAPI 0.16x, routes of an included router only know their own
    # path ("/me", not "/auth/me"). The OpenAPI schema has the full templates,
    # in routing order, through public APIs only.
    return tuple(
        (compile_path(template)[0], template) for template in app.openapi()["paths"]
    )


def route_template(request: Request) -> str:
    for pattern, template in _route_patterns(request.app):
        if pattern.match(request.url.path):
            return template

    # routes outside the schema, such as the docs page or /openapi.json
    for route in request.app.routes:
        if isinstance(route, Route) and route.matches(request.scope)[0] == Match.FULL:
            return route.path

    return UNMATCHED_ROUTE


async def observe_requests(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    start = time.perf_counter()
    status = SERVER_ERROR
    metrics.HTTP_REQUESTS_IN_PROGRESS.inc()
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        metrics.HTTP_REQUESTS_IN_PROGRESS.dec()
        duration = time.perf_counter() - start
        route = route_template(request)

        if route not in EXCLUDED_ROUTES:
            metrics.HTTP_REQUESTS.labels(
                method=request.method, route=route, status=str(status)
            ).inc()
            metrics.HTTP_REQUEST_DURATION.labels(
                method=request.method, route=route
            ).observe(duration)

            logger.log(
                logging.ERROR if status >= SERVER_ERROR else logging.INFO,
                "request",
                extra={
                    "method": request.method,
                    "route": route,
                    "path": request.url.path,
                    "status": status,
                    "duration_ms": round(duration * 1000, 2),
                },
            )
