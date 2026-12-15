import logging

import pytest
from fastapi import Request, Response
from httpx import AsyncClient, codes
from prometheus_client import REGISTRY

from app.core.middleware import observe_requests
from app.main import app


def _requests(method: str, route: str, status: str) -> float:
    value = REGISTRY.get_sample_value(
        "org_app_http_requests_total",
        {"method": method, "route": route, "status": status},
    )
    return value or 0.0


def _duration_count(method: str, route: str) -> float:
    value = REGISTRY.get_sample_value(
        "org_app_http_request_duration_seconds_count",
        {"method": method, "route": route},
    )
    return value or 0.0


async def test_counts_requests_by_route_template_and_status(
    client: AsyncClient,
) -> None:
    before = _requests("GET", "/auth/me", "401")
    before_duration = _duration_count("GET", "/auth/me")

    response = await client.get("/auth/me")

    assert response.status_code == codes.UNAUTHORIZED
    assert _requests("GET", "/auth/me", "401") == before + 1
    assert _duration_count("GET", "/auth/me") == before_duration + 1


async def test_unknown_paths_share_one_route_label(client: AsyncClient) -> None:
    before = _requests("GET", "unmatched", "404")

    await client.get("/does-not-exist-1")
    await client.get("/does-not-exist-2")

    assert _requests("GET", "unmatched", "404") == before + 2


async def test_routes_outside_openapi_use_their_own_path(
    client: AsyncClient,
) -> None:
    before = _requests("GET", "/openapi.json", "200")

    await client.get("/openapi.json")

    assert _requests("GET", "/openapi.json", "200") == before + 1


async def test_probes_are_not_measured(client: AsyncClient) -> None:
    await client.get("/probe/live")
    await client.get("/live")

    assert _requests("GET", "/probe/live", "200") == 0
    assert _requests("GET", "/live", "200") == 0


async def test_logs_one_structured_line_per_request(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="app.request"):
        await client.get("/auth/me")

    records = [r for r in caplog.records if r.name == "app.request"]
    assert len(records) == 1
    record = records[0]
    assert record.levelno == logging.INFO
    assert record.__dict__["route"] == "/auth/me"
    assert record.__dict__["status"] == codes.UNAUTHORIZED
    assert record.__dict__["duration_ms"] >= 0


async def test_unhandled_exception_is_counted_as_500(
    caplog: pytest.LogCaptureFixture,
) -> None:
    request = Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/boom",
            "headers": [],
            "app": app,
        }
    )

    async def failing_call_next(_: Request) -> Response:
        raise RuntimeError("boom")

    before = _requests("POST", "unmatched", "500")

    with caplog.at_level(logging.INFO, logger="app.request"):
        with pytest.raises(RuntimeError):
            await observe_requests(request, failing_call_next)

    assert _requests("POST", "unmatched", "500") == before + 1
    assert caplog.records[-1].levelno == logging.ERROR
