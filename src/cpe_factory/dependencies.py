# Python standard library
from base64 import b64decode

# External modules
import structlog
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.types import PublicKeyTypes
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2AuthorizationCodeBearer
from jose import JWTError
from jose.exceptions import ExpiredSignatureError
from keycloak import KeycloakOpenID
from starlette_context import context

from .config import Settings, get_settings

# Project modules
from .eventlog import EventLogger

log: EventLogger = structlog.get_logger()
settings: Settings = get_settings()

oauth2_scheme = OAuth2AuthorizationCodeBearer(
    tokenUrl="token", authorizationUrl=settings.keycloak_url_auth
)


def decode_pub_key(pub_key: str) -> PublicKeyTypes:
    key_der = b64decode(pub_key.encode())
    return serialization.load_der_public_key(key_der)


async def validate_token(
    token: str = Depends(oauth2_scheme),
    pub_key: str = settings.keycloak_public_key,
    config: Settings = settings,
):
    try:
        access_token = token
        pub_key_decoded = decode_pub_key(pub_key)
        keycloak = KeycloakOpenID(
            server_url=config.keycloak_url_server,
            client_id=config.keycloak_client_id,
            realm_name=config.keycloak_realm,
        )
        key_cloak_options = {"verify_signature": True, "verify_aud": False, "exp": True}
        return keycloak.decode_token(
            token=access_token,
            key=pub_key_decoded,
            algorithms="RS256",
            options=key_cloak_options,
        )
    except ExpiredSignatureError:
        log.msg("Token Decode error", **context.data)
        raise HTTPException(status_code=401, detail="Signature has expired")
    except JWTError as e:
        log.msg("Token Decode error", **context.data)
        raise HTTPException(
            status_code=401, detail=f"Unable to decode token, error: {e}"
        )
