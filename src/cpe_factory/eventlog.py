from typing import Any, Dict

import structlog
from fastapi.encoders import jsonable_encoder
from httpx import HTTPStatusError, RequestError


class EventLogger(structlog.BoundLoggerBase):
    def msg(self, event: str, **event_kw: Dict) -> Any:
        if "error" not in event_kw.keys():
            event_kw["error"] = False
        event_dict: Dict = jsonable_encoder(event_kw)
        return self._proxy_to_logger("msg", event, **event_dict)

    def exception(self, event: str, **event_kw: Dict) -> Any:
        if "exc" in event_kw.keys():
            exc: Any = event_kw["exc"]
            if isinstance(exc, RequestError):
                event_kw["exc"] = {
                    "exception.details": {
                        "request.url": str(exc.request.url),
                        "request.headers": exc.request.headers,
                        "request.method": exc.request.method,
                        "request.content": exc.request.content,
                    },
                    "exception.type": f"{exc.__module__}.{exc.__class__.__name__}",
                    "exception.message": str(exc),
                }
            elif isinstance(exc, HTTPStatusError):
                event_kw["exc"] = {
                    "exception.details": {
                        "request.url": str(exc.request.url),
                        "request.headers": exc.request.headers,
                        "request.method": exc.request.method,
                        "request.content": exc.request.content,
                        "response.status_code": exc.response.status_code,
                        "response.headers": exc.response.headers,
                        "response.content": exc.response.content,
                    },
                    "exception.type": f"{exc.__module__}.{exc.__class__.__name__}",
                    "exception.message": str(exc),
                }
            elif isinstance(exc, Exception):
                event_kw["exc"] = {
                    "exception.type": f"{exc.__class__.__name__}",
                    "exception.message": str(exc),
                }
            event_kw["error"] = True
        self.msg(event, **event_kw)


def configure_logging() -> None:
    structlog.configure(
        processors=[
            structlog.processors.format_exc_info,
            structlog.processors.TimeStamper(),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=EventLogger,
        cache_logger_on_first_use=True,
    )
