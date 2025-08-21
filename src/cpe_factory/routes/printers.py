# External modules
from datetime import datetime
from typing import Any, Dict, List

import structlog
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from starlette_context import context

from ..database.db import PrinterCollection

# Project modules
from ..eventlog import EventLogger
from ..models import Operations, PrinterList, PrinterQueryParams, Printers, Status
from ..modules.util import UpdateOperations, dt2str, mac2EUI, mac2unix

router = APIRouter(prefix="/printers", tags=["Printers"])
log: EventLogger = structlog.get_logger()


@router.post("/", response_description="Create a new printer", response_model=Printers)
async def post(request: Request, payload: Printers):
    payload = await request.json()

    if await PrinterCollection.find_one(
        **dict(name=payload.get("name"))
    ) or await PrinterCollection.find_one(**dict(ip_address=payload.get("ip_address"))):
        log.msg("Printer already exists!", **context.data)
        raise HTTPException(409, detail="Printer already exists!")
    else:
        payload["pid"] = mac2unix(payload.get("mac")).replace(":", "")
        payload["mac"] = mac2EUI(payload.get("mac"))
        payload["status"] = Status.Online.value
        payload["created_on"] = dt2str(datetime.utcnow())
        payload["updated_on"] = dt2str(datetime.utcnow())
        await PrinterCollection.insert_one(payload)
        log.msg("Printer successfully created!")
        return Response(status_code=201, content="Printer successfully created!")


@router.get(
    "/",
    response_model=PrinterList,
    response_description="Get a list of Printers",
    response_model_exclude_none=True,
)
async def get_printer_list(query_params: PrinterQueryParams = Depends()):
    query_filter: Dict[str, Any] = {}
    if query_params.name:
        query_filter["name"] = query_params.name

    if query_params.pid:
        query_filter["pid"] = query_params.pid

    docs: List[Printers] = await PrinterCollection.find(
        query_filter=query_filter, skip=query_params.skip, limit=query_params.limit
    )
    if docs:
        return {"printers": docs}
    else:
        log.msg("Printer not found!", **context.data)
        raise HTTPException(404, detail="Printer not found!")


@router.get(
    "/{pid}",
    response_model=Printers,
    response_description="Get a printer information by ID",
    response_model_exclude_none=True,
)
async def get_printer(pid: str):
    try:
        printer_info: Printers = await PrinterCollection.find_one(**dict(pid=pid))
        if not printer_info:
            log.msg("Printer info not found!", **context.data)
            raise HTTPException(404, detail="Printer info not found!")
        return printer_info
    except InvalidId as e:
        log.msg(e)
        raise HTTPException(400, detail="Invalid ObjectId")


@router.patch("/{pid}", response_description="Update a printer")
async def update_printer(pid: str, request: Request, payload: List[Operations]):
    try:
        payload = await request.json()
        printer_id = await PrinterCollection.find_one(**dict(pid=pid))
        if not printer_id:
            log.msg("Printer ID not found!", **context.data)
            raise HTTPException(404, detail="Printer not found")
        else:
            for item in payload:
                operation = item["op"]
                doc = await PrinterCollection.find_one(**dict(pid=pid))

                if operation == "add":
                    patched = await UpdateOperations.add(doc, item)
                    await PrinterCollection.update_one(pid, patched)

                elif operation == "remove":
                    get_list = await UpdateOperations.remove(doc, item)
                    await PrinterCollection.update_one(pid, get_list[0], get_list[1])

                elif operation == "replace":
                    printer_name = await PrinterCollection.find_one(
                        **dict(name=item.get("value"))
                    )
                    printer_ip = await PrinterCollection.find_one(
                        **dict(ip_address=item.get("value"))
                    )
                    if item["path"] == "/name":
                        if printer_name:
                            log.msg("Duplicate printer name", **context.data)
                            raise HTTPException(409, detail="Duplicate printer name")
                        patched2 = await UpdateOperations.replace(doc, item)
                        await PrinterCollection.update_one(pid, patched2)
                    elif item["path"] == "/ip_address":
                        if printer_ip:
                            log.msg("Duplicate printer ip", **context.data)
                            raise HTTPException(409, detail="Duplicate printer ip")
                        patched3 = await UpdateOperations.replace(doc, item)
                        await PrinterCollection.update_one(pid, patched3)
                    patched4 = await UpdateOperations.replace(doc, item)
                    await PrinterCollection.update_one(pid, patched4)
                elif (
                    operation != "add"
                    or operation != "remove"
                    or operation != "replace"
                ):
                    log.msg(f"Invalid operation type: {operation}", **context.data)
                    raise HTTPException(
                        400, detail=f"Invalid operation type: {operation}"
                    )
            log.msg("Printer updated successfully", **context.data)
            return {"Printer Updated": Response(status_code=200)}
    except InvalidId as e:
        log.msg(e)
        raise HTTPException(400, detail="Invalid ObjectId")


@router.delete("/{pid}", response_description="Remove a printer by ID")
async def delete_printer(pid: str):
    try:
        printer_id = await PrinterCollection.find_one(pid=pid)
        if printer_id:
            await PrinterCollection.delete_one(pid)
            log.msg("Printer successfully deleted", **context.data)
            Response(status_code=200, content="Printer successfully deleted")
        else:
            log.msg("Printer ID not found", **context.data)
            raise HTTPException(404, detail="Printer ID not found")
    except InvalidId as e:
        log.msg(e)
        raise HTTPException(400, detail="Invalid ObjectId")
