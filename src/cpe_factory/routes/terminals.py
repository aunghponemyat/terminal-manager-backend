# Python standard library
import random
import re
import string
from datetime import datetime
from typing import Any, Dict, List

# External modules
import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from starlette_context import context

from ..config import Settings, get_settings
from ..database.db import Terminalcollection

# Project modules
from ..eventlog import EventLogger
from ..models import (
    Operations,
    ProvisionStatus,
    Status,
    Terminal,
    TerminalQueryParams,
    TerminalsList,
)
from ..modules.util import UpdateOperations, dt2str, ipaddr, mac2EUI, mac2unix, sanitize

router = APIRouter(prefix="/terminals", tags=["Terminals"])
settings: Settings = get_settings()
log: EventLogger = structlog.get_logger()


@router.post("/", response_description="Create a new terminal", response_model=Terminal)
async def create_terminal(request: Request, payload: Terminal):
    payload = await request.json()
    terminal_name = await Terminalcollection.find_one(**dict(name=payload.get("name")))
    terminal_ip = await Terminalcollection.find_one(
        **dict(mgmt_ip=payload.get("mgmt_ip"))
    )
    terminal_mac = await Terminalcollection.find_one(
        **dict(mac=mac2EUI(payload.get("mac")))
    )
    if terminal_name or terminal_mac or terminal_ip:
        log.msg(
            "Terminal with the same name, mac or ip address already exists!",
            **context.data,
        )
        raise HTTPException(status_code=409, detail="Terminal already exists")
    payload["tid"] = mac2unix(payload.get("mac")).replace(":", "")
    payload["mac"] = mac2EUI(payload.get("mac"))
    payload["api_key"] = "".join(random.sample(string.hexdigits, k=8))
    payload["status"] = Status.Offline.value
    payload["task_status"] = ProvisionStatus.Idle.value
    payload["created_on"] = dt2str(datetime.utcnow())
    payload["updated_on"] = dt2str(datetime.utcnow())
    # try:
    await Terminalcollection.insert(payload)
    log.msg("Created new terminal", **context.data)
    return Response(status_code=201, content="Terminal created successfully")
    # except HTTPException as e:
    #     log.msg(e)
    #     return HTTPException


@router.get("/", response_model=TerminalsList, response_model_exclude_none=True)
async def get_terminal_list(
    query_params: TerminalQueryParams = Depends(),
):
    query_filter: List[Dict[str, Any]] = {}

    if query_params.name:
        query_filter["name"] = query_params.name
        pattern = re.compile(query_params.name, re.IGNORECASE)
        terminals = await Terminalcollection.find()
        matched = [
            terminal for terminal in terminals if pattern.search(terminal["name"])
        ]
        if matched:
            return TerminalsList(terminals=matched)

    if query_params.tid:
        query_filter["tid"] = query_params.tid

    if query_params.limit == 0:
        log.msg("Limit value must be greater than zero", **context.data)
        raise HTTPException(400, detail="Limit cannot be zero")

    docs: List[Terminal] = await Terminalcollection.find(
        query_filter=query_filter,
        skip=query_params.skip,
        limit=query_params.limit,
    )

    if docs:
        return TerminalsList(terminals=docs, total=len(docs))
    log.msg("Terminal not found!", **context.data)
    raise HTTPException(404, detail="Terminal not found!")


@router.get(
    "/{tid}",
    response_description="Get a single terminal by mac",
    response_model=Terminal,
)
async def get_terminal(
    tid: str,
) -> JSONResponse:
    terminal_info = await Terminalcollection.find_one(**dict(tid=tid))
    if not terminal_info:
        log.msg("Terminal not found", **context.data)
        raise HTTPException(status_code=404, detail="Terminal not found")
    resp = sanitize(terminal_info)
    resp.pop("_id", None)
    log.msg("Terminal info retrieved!", **context.data)
    return JSONResponse(content=resp, status_code=200)


@router.get(
    "/search/results",
    response_description="Get terminal names & tids for search",
)
async def get_search():
    result = await Terminalcollection.project()
    return result


@router.patch(
    "/{tid}",
    response_description="Update a Terminal using Jsonpatch operations",
)
async def update_terminal(tid: str, request: Request, payload: List[Operations]):
    payload = await request.json()
    data = await Terminalcollection.find_one(**dict(tid=tid))
    if not data:
        log.msg("Terminal not found!", **context.data)
        raise HTTPException(404, detail="Terminal not found!")
    for item in payload:
        operation = item["op"]
        doc = await Terminalcollection.find_one(**dict(tid=tid))
        if operation == "add":
            patched = await UpdateOperations.add(doc, item)
            await Terminalcollection.update_patch(tid, patched)

        elif operation == "replace":
            if item["path"] == "/mac":
                if await Terminalcollection.find_one(
                    **dict(mac=mac2EUI(item.get("value")))
                ):
                    log.msg("Duplicate mac", **context.data)
                    raise HTTPException(409, detail="Duplicate mac")
                item["value"] = mac2EUI(item.get("value"))
                patched2 = await UpdateOperations.replace(doc, item)
                await Terminalcollection.update_patch(tid, patched2)
            elif item["path"] == "/name":
                if await Terminalcollection.find_one(**dict(name=item.get("value"))):
                    log.msg("Duplicate name", **context.data)
                    raise HTTPException(409, detail="Duplicate name")
                patched3 = await UpdateOperations.replace(doc, item)
                await Terminalcollection.update_patch(tid, patched3)
            elif item["path"] == "/mgmt_ip":
                if await Terminalcollection.find_one(
                    **dict(mgmt_ip=ipaddr(item.get("value")))
                ):
                    log.msg("Duplicate ip", **context.data)
                    raise HTTPException(409, detail="Duplicate ip")
                patched4 = await UpdateOperations.replace(doc, item)
                await Terminalcollection.update_patch(tid, patched4)
            patched5 = await UpdateOperations.replace(doc, item)
            await Terminalcollection.update_patch(tid, patched5)

        elif operation == "remove":
            get_list = await UpdateOperations.remove(doc, item)
            await Terminalcollection.update_remove(tid, get_list[0], get_list[1])

        elif operation != "add" or operation != "remove" or operation != "replace":
            log.msg(f"Invalid operation type: {operation}", **context.data)
            raise HTTPException(400, detail=f"Invalid operation type: {operation}")
    log.msg("Terminal updated successfully", **context.data)
    return {"Terminal updated": Response(status_code=200), "value": payload}


@router.delete("/{tid}", response_description="Delete a terminal")
async def remove_terminal(tid: str):
    terminal_info = await Terminalcollection.find_one(tid=tid)
    if not terminal_info:
        log.msg("Terminal not found", **context.data)
        raise HTTPException(status_code=404, detail="Terminal not found")
    await Terminalcollection.delete(tid)
    log.msg("Terminal is deleted!", **context.data)
    return {"Terminal deleted": Response(status_code=204)}
