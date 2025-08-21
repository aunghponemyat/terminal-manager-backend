# Python standard library
from datetime import datetime
from typing import Any, Dict, List

# External modules
import structlog
from bson.errors import InvalidId
from bson.objectid import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from starlette_context import context

from ..database.db import Device_ConfigCollection

# Project modules
from ..eventlog import EventLogger
from ..models import (
    Device_Config,
    Device_ConfigList,
    Device_ConfigQueryParams,
    Operations,
)
from ..modules.util import UpdateOperations

router = APIRouter(prefix="/device_configs", tags=["configs"])

log: EventLogger = structlog.get_logger()


# add new cpe's device config
@router.post(
    "/",
    response_description="Create a new cpe's device config",
    response_model=Device_Config,
    summary="Add new devie config",
)
async def post(request: Request, payload: Device_Config):
    payload = await request.json()
    device_name = await Device_ConfigCollection.find_one(
        **dict(model_name=payload.get("model_name"))
    )
    device_sname = await Device_ConfigCollection.find_one(
        **dict(short_code=payload.get("short_code"))
    )
    if device_name or device_sname:
        log.msg("CPE's device config already exists!", **context.data)
        raise HTTPException(409, detail="CPE's device config already exists!")
    else:
        payload["created_on"] = datetime.utcnow()
        payload["updated_on"] = datetime.utcnow()
        await Device_ConfigCollection.insert_one(payload)
        log.msg("CPE Provisioning config is successfully created.", **context.data)
        return Response(status_code=201, content="CPE's device config created")


# get all cpe's device config
@router.get(
    "/",
    response_model=Device_ConfigList,
    response_model_exclude_none=True,
)
async def get_device_config_list(
    query_params: Device_ConfigQueryParams = Depends(),
):
    query_filter: Dict[str, Any] = {}
    if query_params.id:
        query_filter["_id"] = ObjectId(query_params.id)

    if query_params.model_name:
        query_filter["model_name"] = query_params.model_name

    if query_params.vendor:
        query_filter["vendor"] = query_params.vendor

    if query_params.short_code:
        query_filter["short_code"] = query_params.short_code

    docs: List[Device_Config] = await Device_ConfigCollection.find(
        query_filter=query_filter, skip=query_params.skip, limit=query_params.limit
    )
    if docs:
        return {"device_config": docs}
    else:
        raise HTTPException(status_code=404, detail="CPE's device info not found!")


@router.get(
    "/{id}",
    response_model=Device_Config,
    response_model_exclude_none=True,
)
async def get_device_config_by_id(id: str):
    try:
        object_id = ObjectId(id)
        model_config = await Device_ConfigCollection.find_one(**dict(_id=object_id))
        if not model_config:
            log.msg("Requested CPE's device config not found")
            raise HTTPException(
                status_code=404, detail="Requested CPE's device config not found"
            )
        else:
            return model_config
    except InvalidId as e:
        log.msg(e)
        raise HTTPException(400, detail="Invalid ObjectId")


# update cpe's device config with id
@router.patch(
    "/{id}",
    response_description="Successfully Update cpe's device config",
)
async def update_device_config_models(
    id: str, request: Request, payload: List[Operations]
):
    payload = await request.json()
    try:
        device_id = await Device_ConfigCollection.find_one(**dict(_id=ObjectId(id)))

        if not device_id:
            log.msg("Requested CPE's device info not found!", **context.data)
            raise HTTPException(404, detail="Requested CPE's device info not found!")
        for item in payload:
            operation = item["op"]
            doc = await Device_ConfigCollection.find_one(**dict(_id=ObjectId(id)))

            if operation == "replace":
                if item["path"] == "/model_name":
                    if await Device_ConfigCollection.find_one(
                        **dict(model_name=item.get("value"))
                    ):
                        log.msg("Duplicate model name", **context.data)
                        raise HTTPException(409, detail="Duplicate model name")
                    patched = await UpdateOperations.replace(doc, item)
                    await Device_ConfigCollection.update_one(id, patched)
                elif item["path"] == "/short_code":
                    if await Device_ConfigCollection.find_one(
                        **dict(short_code=item.get("value"))
                    ):
                        log.msg("Duplicate short code", **context.data)
                        raise HTTPException(409, detail="Duplicate short code")
                    patched2 = await UpdateOperations.replace(doc, item)
                    await Device_ConfigCollection.update_one(id, patched2)
                patched3 = await UpdateOperations.replace(doc, item)
                await Device_ConfigCollection.update_one(id, patched3)

            elif operation == "remove":
                get_list = await UpdateOperations.remove(doc, item)
                await Device_ConfigCollection.update_one(id, get_list[0], get_list[1])

            elif operation == "add":
                patched4 = await UpdateOperations.add(doc, item)
                await Device_ConfigCollection.update_one(id, patched4)
            elif operation != "replace" or operation != "add" or operation != "remove":
                log.msg("Invalid operation", **context.data)
                raise HTTPException(409, detail=f"Invalid operation: {operation}")
        log.msg("Device config updated successfully", **context.data)
        return {"Device config updated": Response(status_code=200)}
    except InvalidId as e:
        log.msg(e)
        raise HTTPException(400, detail="Invalid ObjectId")


# deleted cpe's device cofig with id
@router.delete(
    "/{id}",
    response_description="Delete cpe's device config",
)
async def remove_device_config(id: str):
    try:
        device_id = await Device_ConfigCollection.find_one(**dict(_id=ObjectId(id)))
        if device_id:
            await Device_ConfigCollection.delete_one(id)
            log.msg("CPE's device config is successfully deleted!", **context.data)
            return {"Device config updated": Response(status_code=200)}
        else:
            log.msg("Requested cpe's device config not found!", **context.data)
            raise HTTPException(
                status_code=404, detail="Requested cpe's device config not found!"
            )
    except InvalidId as e:
        log.msg(e)
        raise HTTPException(400, detail="Invaild ObjectId")
