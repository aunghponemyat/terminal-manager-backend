import httpx
import pytest

from cpe_factory import __version__


def test_version():
    assert __version__ == "1.2.0"


@pytest.mark.asyncio
async def test_healthcheck(client):
    r: httpx.Response = await client.get("/healthcheck")
    assert r.status_code == 200
    assert r.json() == {"healthcheck": "OK"}
