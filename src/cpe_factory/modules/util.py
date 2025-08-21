# Python Standard Library
import re
from copy import deepcopy
from datetime import datetime
from ipaddress import IPv4Address

import structlog

# External Modules
from bson import ObjectId
from fastapi import HTTPException
from jsonpatch import apply_patch
from jsonpointer import JsonPointerException
from netaddr import EUI, mac_eui48, mac_unix_expanded, valid_mac
from starlette_context import context

# Project modules
from ..config import Settings, get_settings
from ..eventlog import EventLogger

settings: Settings = get_settings()
log: EventLogger = structlog.get_logger()


def dt2str(dt: datetime):
    new_date = dt.isoformat("T") + "Z"

    return new_date


def mac2unix(mac: str):
    if not valid_mac(mac):
        log.msg("Invalid Mac address format", **context.data)
        raise HTTPException(422, detail="Invalid Mac format")
    mac2tid = str(EUI(mac, dialect=mac_unix_expanded))
    return mac2tid.replace(":", "")


class UpdateOperations:
    @classmethod
    async def add(cls, data: dict, item: dict):
        field = item["path"]
        cat = re.findall(r"\b\w+\b", field)
        if len(cat) == 1:
            if cat[0] in data:
                log.msg(f"Field {cat[0]} already exists", **context.data)
                raise HTTPException(409, detail=f"Field {cat[0]} already exists")
            list = [item]
            patched = apply_patch(data, list)
            patched["updated_on"] = dt2str(datetime.utcnow())
            return patched
        if len(cat) == 2:
            try:
                if cat[0] not in data:
                    log.msg(f"Field {cat[0]} not found", **context.data)
                    raise HTTPException(404, detail=f"Field {cat[0]} not found")

                if cat[1] in data[cat[0]]:
                    log.msg(f"Field {cat[1]} already exists", **context.data)
                    raise HTTPException(409, detail=f"Field {cat[1]} already exists")
                list = [item]
                patched = apply_patch(data, list)
                patched["updated_on"] = dt2str(datetime.utcnow())
                return patched
            except JsonPointerException as e:
                log.msg(e)
                raise HTTPException(400, detail="Invalid input")

    @classmethod
    async def remove(cls, data: dict, item: dict):
        field = item["path"]
        cat = re.findall(r"\b\w+\b", field)
        if len(cat) == 1:
            if cat[0] not in data:
                log.msg(f"Field {cat[0]} not found", **context.data)
                raise HTTPException(404, detail=f"Field {cat[0]} not found!")
            list = [item]
            patched = apply_patch(data, list)
            patched["updated_on"] = dt2str(datetime.utcnow())
            result = [patched, cat[0]]
            return result
        if len(cat) == 2:
            if cat[0] not in data:
                log.msg(f"Field {cat[0]} not found", **context.data)
                raise HTTPException(404, detail=f"Field {cat[0]} not found!")
            if cat[1] not in data[cat[0]]:
                log.msg(f"Field {cat[1]} not found", **context.data)
                raise HTTPException(404, detail=f"Field {cat[1]} not found")
            list = [item]
            patched = apply_patch(data, list)
            patched["updated_on"] = dt2str(datetime.utcnow())
            result = [patched, cat[1]]
            return result

    @classmethod
    async def replace(cls, data: dict, item: dict):
        field = item["path"]
        cat = re.findall(r"\b\w+\b", field)
        if len(cat) == 1:
            if cat[0] not in data:
                log.msg(f"Field {cat[0]} not found", **context.data)
                raise HTTPException(404, detail=f"Field {cat[0]} not found!")
            if cat[0] == "mac":
                list = [item]
                patched = apply_patch(data, list)
                patched["tid"] = mac2unix(patched.get("mac"))
                return patched
            list = [item]
            patched = apply_patch(data, list)
            patched["updated_on"] = dt2str(datetime.utcnow())
            return patched
        if len(cat) == 2:
            if cat[0] not in data:
                log.msg(f"Field {cat[0]} not found", **context.data)
                raise HTTPException(404, detail=f"Field {cat[0]} not found!")
            if cat[1] not in data[cat[0]]:
                log.msg(f"Field {cat[1]} not found", **context.data)
                raise HTTPException(404, detail=f"Field {cat[1]} not found")
            list = [item]
            patched = apply_patch(data, list)
            patched["updated_on"] = dt2str(datetime.utcnow())
            return patched


def mac2EUI(mac):
    if not valid_mac(mac):
        log.msg("Invalid Mac address format", **context.data)
        raise HTTPException(422, detail="Invalid Mac format")
    return str(EUI(mac, dialect=mac_eui48))


def ipaddr(ip):
    try:
        IPv4Address(ip)
    except ValueError as e:
        log.msg(e)
        raise HTTPException(422, detail="Invalid ip format")
    return ip


def sanitize(keyval):
    if isinstance(keyval, str):
        return keyval
    if isinstance(keyval, list):
        keyval = [sanitize(each) for each in keyval]
    if isinstance(keyval, dict):
        cp_keyval = deepcopy(keyval)
        for key, val in cp_keyval.items():
            if isinstance(val, ObjectId):
                val = str(val)
            if isinstance(val, datetime):
                val = dt2str(val)
            if "." in key:
                keyval.pop(key)
                key = key.replace(".", "_")
            if isinstance(val, dict):
                val = sanitize(val)
            if isinstance(val, list):
                val = [sanitize(each) for each in val]
            keyval[key] = val
    return keyval
