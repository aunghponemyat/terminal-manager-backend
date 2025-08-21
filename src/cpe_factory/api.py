import os

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette_context import plugins
from starlette_context.middleware import RawContextMiddleware

from .__init__ import __version__
from .config import Settings, get_settings
from .middleware import configure_middleware
from .routes import builtins, device_config, printers, provision_tasks, terminals
from .static_files import file_server


class FactoryAPI(FastAPI):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.name = __name__
        self.version = __version__
        self.title = "CPE Factory API"


def create_app(settings: Settings = get_settings()) -> FactoryAPI:
    app = FactoryAPI()
    current_dir = os.path.dirname(os.path.abspath(__file__))
    static_dir = os.path.join(current_dir, "static_files")
    assets_dir = os.path.join(static_dir, "assets")

    app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")
    app.include_router(file_server.router, prefix=settings.file_server_routes_prefix)
    app.include_router(builtins.router)
    app.include_router(terminals.router)
    app.include_router(device_config.router)
    app.include_router(printers.router)
    app.include_router(
        provision_tasks.router, prefix=settings.provision_task_routes_prefix
    )
    app.add_middleware(
        RawContextMiddleware,
        plugins=(plugins.RequestIdPlugin(), plugins.UserAgentPlugin()),
    )

    configure_middleware(app)
    return app
