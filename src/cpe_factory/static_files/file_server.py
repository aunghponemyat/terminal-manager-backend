import os

import structlog
from fastapi import APIRouter

# Project modules
from ..eventlog import EventLogger

router = APIRouter(tags=["assets"])
log: EventLogger = structlog.get_logger()


@router.get("/assets")
def files():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    remote_path = os.path.join(current_dir, "assets")
    files = os.listdir(remote_path)
    return files
