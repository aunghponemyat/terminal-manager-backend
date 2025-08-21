from unittest.mock import patch

import httpx
import pytest
import structlog
from dotenv import load_dotenv
from fastapi.testclient import TestClient

from cpe_factory.config import get_settings
from cpe_factory.eventlog import EventLogger
from cpe_factory.main import app


async def override_dependency():
    return None


log: EventLogger = structlog.get_logger()
mock_list = [
    {
        "name": "terminal1",
        "tid": "00f0caef2c82",
        "mac": "00-F0-CA-EF-2C-82",
        "mgmt_ip": "172.16.255.20",
        "product_model": "mini pc-type1",
        "rack": "rack1",
        "api_key": "8abc7Gkp",
        "location": "HRPN",
        "status": "online",
    },
    {
        "name": "terminal2",
        "tid": "000ec4ce1608",
        "mac": "00-0E-C4-CE-16-08",
        "mgmt_ip": "172.16.255.10",
        "product_model": "mini pc-type2",
        "rack": "rack1",
        "api_key": "bcdH11k2",
        "location": "HRPN",
        "status": "online",
    },
]


@pytest.mark.asyncio
async def test_get_terminals(client):
    load_dotenv()


settings = get_settings()


client = TestClient(app)


@pytest.mark.asyncio
async def test_get_terminals_by_queryparams(client):
    client = TestClient(app)
    query_param_name = "terminal1"
    query_param_tid = "00f0caef2c82"
    query_param_limit = 0
    result_name = {"terminals": [mock_list[0]]}
    result_tid = {
        "terminals": [mock_list[0]],
    }
    with patch(
        "cpe_factory.database.db.Terminalcollection.find",
        return_value=result_name["terminals"],
    ):
        if query_param_name:
            r = client.get("/terminals/", params={"name": query_param_name})
            assert r.status_code == 200
            assert r.json() == result_name
        if query_param_tid:
            r: httpx.Response = client.get(
                "/terminals/", params={"tid": query_param_tid}
            )
            assert r.status_code == 200
            assert r.json() == result_tid
        if query_param_limit == 0:
            r: httpx.Response = client.get(
                "/terminals/", params={"limit": query_param_limit}
            )
            assert r.status_code == 400
            assert r.json() == {"detail": "Limit cannot be zero"}


@pytest.mark.asyncio
async def test_create_terminals(client):
    r: httpx.Response = await client.post("/terminals/", json=mock_list[0])
    if r.status_code == 200:
        assert r.status_code == 200
        assert r.content == "Terminal created successfully"
    if r.status_code == 409:
        assert r.status_code == 409
        assert r.json() == {"detail": "Terminal already exists"}


@pytest.mark.asyncio
async def test_get_terminal_by_tid(client):

    with patch(
        "cpe_factory.database.db.Terminalcollection.find_one",
        return_value=mock_list[0],
    ):
        r: httpx.Response = await client.get(f'/terminals/{mock_list[0]["tid"]}')
    assert r.status_code == 200
    assert r.json() == mock_list[0]
