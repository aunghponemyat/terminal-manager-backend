import httpx
import pytest

from cpe_factory.api import create_app


@pytest.fixture
def client():
    transport = httpx.ASGITransport(app=create_app(), client=("192.0.2.1", 1234))
    test_client = httpx.AsyncClient(
        transport=transport, base_url="https://factory-manager-api.dev"
    )
    yield test_client
