from httpx import AsyncClient, codes
from prometheus_client import REGISTRY

from app.core.database_session import new_async_session
from app.main import app
from app.probe.views import _burn_cpu


async def test_live_probe(client: AsyncClient) -> None:
    response = await client.get(app.url_path_for("live_probe"))

    assert response.status_code == codes.OK
    assert response.text == '"ok"'


async def test_health_probe(client: AsyncClient) -> None:
    response = await client.get(app.url_path_for("health_probe"))

    assert response.status_code == codes.OK
    assert response.text == '"app and database ok"'


async def test_root_live(client: AsyncClient) -> None:
    response = await client.get("/live")

    assert response.status_code == codes.OK
    assert response.text == '"ok"'


async def test_root_health(client: AsyncClient) -> None:
    response = await client.get("/health")

    assert response.status_code == codes.OK
    assert response.text == '"app and database ok"'


async def test_load(client: AsyncClient) -> None:
    response = await client.get("/load")

    assert response.status_code == codes.OK
    assert response.text == '"ok"'


def test_burn_cpu() -> None:
    _burn_cpu(0.01)


class _BrokenSession:
    async def execute(self, *_: object) -> None:
        raise OSError("connection refused")


async def test_health_probe_returns_503_when_database_is_down(
    client: AsyncClient,
) -> None:
    app.dependency_overrides[new_async_session] = _BrokenSession

    response = await client.get(app.url_path_for("health_probe"))

    assert response.status_code == codes.SERVICE_UNAVAILABLE
    assert response.json() == {"detail": "database unavailable"}
    assert REGISTRY.get_sample_value("org_app_database_up") == 0


async def test_health_probe_sets_database_up(client: AsyncClient) -> None:
    await client.get(app.url_path_for("health_probe"))

    assert REGISTRY.get_sample_value("org_app_database_up") == 1
