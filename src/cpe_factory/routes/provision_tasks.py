# Python Standard Library
from datetime import datetime
from typing import Any, Dict, List

# External modules
import structlog
from bson.errors import InvalidId
from bson.objectid import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from starlette_context import context

from ..database.db import (
    Device_ConfigCollection,
    ProvisionTaskCollection,
    Terminalcollection,
)

# Project modules
from ..eventlog import EventLogger
from ..models import Operations, ProvisionTask, Tasklist, TaskQueryParams
from ..modules.util import UpdateOperations

router = APIRouter(tags=["Provision Tasks API"])
log: EventLogger = structlog.get_logger()


@router.post("/provision_tasks", response_description="Create a new provisioning task")
async def create_task(request: Request, payload: ProvisionTask):
    try:
        payload = await request.json()
        payload_terminal = payload.get("terminal")
        payload_dconf = payload.get("device_config")
        terminal = await Terminalcollection.find_one(
            **dict(_id=ObjectId(payload_terminal))
        )
        device_config = await Device_ConfigCollection.find_one(
            **dict(_id=ObjectId(payload_dconf))
        )
        duplicate = await ProvisionTaskCollection.find_one(
            **dict(terminal=ObjectId(payload_terminal))
        )

        if not terminal or not device_config:
            log.msg("Terminal ID or Device Config ID not found!", **context.data)
            raise HTTPException(
                404, detail="Terminal ID or Device Config ID not found!"
            )
        elif duplicate:
            log.msg("Provision task for this terminal already exists", **context.data)
            raise HTTPException(409, detail="Provision task already exists")

        payload["terminal"] = ObjectId(payload_terminal)
        payload["device_config"] = ObjectId(payload_dconf)
        payload["created_on"] = datetime.utcnow()
        payload["updated_on"] = datetime.utcnow()
        await ProvisionTaskCollection.insert_one(payload)
        log.msg("Provision task successfully created!", **context.data)
        return Response(status_code=201, content="Provision task successfully created!")
    except InvalidId as e:
        log.msg(e)
        raise HTTPException(422, detail="Invalid ObjectId")


@router.get(
    "/provision_tasks",
    response_description="Get all provision tasks",
    response_model=Tasklist,
    response_model_exclude_none=True,
)
async def get_task_list(query_params: TaskQueryParams = Depends()):
    query_filter: Dict[str, Any] = {}
    if query_params.id:
        query_filter["_id"] = ObjectId(query_params.id)
    docs: List[ProvisionTask] = await ProvisionTaskCollection.find(
        query_filter=query_filter, skip=query_params.skip, limit=query_params.limit
    )
    if docs:
        return {"provision_tasks": docs}
    else:
        log.msg("Provision task not found!", **context.data)
        raise HTTPException(404, detail="Provision task not found!")


@router.get(
    "/provision_tasks/{id}",
    response_description="Get a provison task by ID",
    response_model=ProvisionTask,
    response_model_exclude_none=True,
)
async def get_task(id: str):
    try:
        provision_task: ProvisionTask = await ProvisionTaskCollection.find_one(
            **dict(_id=ObjectId(id))
        )
        if not provision_task:
            log.msg("Provision task not found!", **context.data)
            raise HTTPException(404, detail="Provision task not found!")
        else:
            return provision_task
    except InvalidId as e:
        log.msg(e)
        raise HTTPException(422, detail="Invalid ObjectId")


@router.patch(
    "/provision_tasks/{id}", response_description="Update provision task by ID"
)
async def update(id: str, request: Request, payload: List[Operations]):
    payload = await request.json()
    try:
        data = await ProvisionTaskCollection.find_one(**dict(_id=ObjectId(id)))
        if not data:
            log.msg("Provision task not found!", **context.data)
            raise HTTPException(404, detail="Provision task not found!")

        for item in payload:
            doc = await ProvisionTaskCollection.find_one(**dict(_id=ObjectId(id)))
            operation = item["op"]
            path = item["path"]
            if operation == "add":
                patched = await UpdateOperations.add(doc, item)
                await ProvisionTaskCollection.update_one(id, patched)

            elif operation == "remove":
                get_list = await UpdateOperations.remove(doc, item)
                await ProvisionTaskCollection.update_one(id, get_list[0], get_list[1])

            elif operation == "replace" and item["path"] == "/terminal":
                if not await Terminalcollection.find_one(
                    **dict(_id=ObjectId(item.get("value")))
                ):
                    log.msg("Terminal not found", **context.data)
                    raise HTTPException(404, detail="Terminal not found")
                elif await ProvisionTaskCollection.find_one(
                    **dict(terminal=ObjectId(item.get("value")))
                ):
                    log.msg(
                        "Provision task for this terminal already exists",
                        **context.data,
                    )
                    raise HTTPException(
                        409,
                        detail="Provision task already exists for this terminal",
                    )
                item["value"] = ObjectId(item.get("value"))
                patched2 = await UpdateOperations.replace(doc, item)
                await ProvisionTaskCollection.update_one(id, patched2)

            elif operation == "replace" and item["path"] == "/device_config":
                if not await Device_ConfigCollection.find_one(
                    **dict(_id=ObjectId(item.get("value")))
                ):
                    log.msg("Device config not found", **context.data)
                    raise HTTPException(404, detail="Device config not found")
                item["value"] = ObjectId(item.get("value"))
                patched3 = await UpdateOperations.replace(doc, item)
                await ProvisionTaskCollection.update_one(id, patched3)

            elif operation == "replace" and (
                path != "/terminal" or path != "/device_config"
            ):
                pathced4 = await UpdateOperations.replace(doc, item)
                await ProvisionTaskCollection.update_one(id, pathced4)

            elif operation != "add" or operation != "remove" or operation != "replace":
                log.msg(f"Invalid operation type: {operation}", **context.data)
                raise HTTPException(422, detail=f"Invalid operation type: {operation}")
        log.msg("Provision task updated successfully", **context.data)
        return {"Provision task updated": Response(status_code=200)}
    except InvalidId as e:
        log.msg(e)
        raise HTTPException(422, detail=f"Invalid ObjectId: {e}")


@router.delete(
    "/provision_tasks/{id}", response_description="Delete provision task by ID"
)
async def remove_task(id: str):
    try:
        provision_task = await ProvisionTaskCollection.find_one(_id=ObjectId(id))
        if provision_task:
            await ProvisionTaskCollection.delete_one(id)
            log.msg("Provision task deleted successfully", **context.data)
            Response(status_code=200)
        else:
            log.msg("Provision task not found", **context.data)
            raise HTTPException(404, detail="Provision task not found")
    except InvalidId as e:
        log.msg(e)
        raise HTTPException(400, detail="Invalid ObjectId")
