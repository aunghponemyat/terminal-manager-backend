import structlog
from fastapi import APIRouter
from starlette_context import context

from ..eventlog import EventLogger
from ..models import ErrorMessage

log: EventLogger = structlog.get_logger()

router = APIRouter(
    tags=["internal"],
    responses={
        404: {
            "model": ErrorMessage,
            "title": "Not Found",
        },
        503: {
            "model": ErrorMessage,
            "title": "Service Temporarily Unavailable",
        },
    },
)


@router.get("/healthcheck")
async def healthcheck():
    log.msg("healthcheck", **context)
    return {"healthcheck": "OK"}
