from functools import lru_cache

from pydantic import BaseSettings, Field


class Settings(BaseSettings):
    app_root_path: str = Field(
        default="", title="Application Root Path", description="ASGI root_path variable"
    )
    LOG_FORMAT: str = "logfmt"

    db_host: str = "localhost"
    db_name: str = "resource_manager"
    db_port: str = "27017"

    keycloak_url_server: str = "keycloak.test"
    keycloak_url_auth: str = "auth"
    keycloak_client_id: str = "factory-manager"
    keycloak_realm: str = "dev"
    keycloak_public_key: str = ""

    printer_routes_prefix: str = Field(default="", title="Printer Routes Prefix")
    provision_task_routes_prefix: str = Field(
        default="", title="Provision Tasks Routes Prefix"
    )
    file_server_routes_prefix: str = Field(default="", title="Fileserver Routes Prefix")

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()
