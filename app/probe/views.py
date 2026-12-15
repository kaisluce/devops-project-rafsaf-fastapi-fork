import logging
import typing

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import metrics
from app.core.database_session import new_async_session

logger = logging.getLogger(__name__)

DATABASE_UNAVAILABLE = "database unavailable"

router = APIRouter()


@router.get("/live", response_model=str)
async def live_probe() -> typing.Literal["ok"]:
    # Liveness: no database access, so a database outage does not make
    # Kubernetes restart every pod.
    return "ok"


@router.get(
    "/health",
    response_model=str,
    responses={503: {"description": DATABASE_UNAVAILABLE}},
)
async def health_probe(
    session: AsyncSession = Depends(new_async_session),
) -> typing.Literal["app and database ok"]:
    # Readiness: a pod that cannot reach the database is taken out of the
    # Service until it can again.
    try:
        await session.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError) as e:
        metrics.DATABASE_UP.set(0)
        logger.error(
            "health check failed",
            extra={"check": "database", "error": type(e).__name__},
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=DATABASE_UNAVAILABLE,
        )

    metrics.DATABASE_UP.set(1)
    return "app and database ok"


root_router = APIRouter()


@root_router.get("/live", response_model=str)
async def root_live() -> typing.Literal["ok"]:
    return await live_probe()


@root_router.get(
    "/health",
    response_model=str,
    responses={503: {"description": DATABASE_UNAVAILABLE}},
)
async def root_health(
    session: AsyncSession = Depends(new_async_session),
) -> typing.Literal["app and database ok"]:
    return await health_probe(session)
