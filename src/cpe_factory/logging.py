import structlog


def reset_logger() -> None:
    if structlog.is_configured():
        structlog.reset_defaults()


def configure_logger(log_format: str = "logfmt") -> None:
    reset_logger()

    shared_processors = [
        structlog.processors.TimeStamper(),
    ]

    if log_format == "json":
        processors = shared_processors + [
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer(),
        ]
    else:
        processors = shared_processors + [
            structlog.dev.ConsoleRenderer(),
        ]

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.BoundLogger,
    )
