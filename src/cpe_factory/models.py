# External module
from datetime import datetime
from enum import Enum
from ipaddress import IPv4Address
from typing import List, Optional, Union

import structlog
from bson.errors import InvalidId
from bson.objectid import ObjectId
from fastapi import HTTPException, Query
from netaddr import EUI, mac_eui48, valid_mac
from pydantic import BaseModel, Extra, Field, validator

from .config import Settings, get_settings
from .eventlog import EventLogger

settings: Settings = get_settings()
log: EventLogger = structlog.get_logger()


class ErrorMessage(BaseModel):
    detail: str = Field(title="Detail", description="Error information")


default_responses = {
    404: {
        "model": ErrorMessage,
        "title": "Not Found",
    },
    503: {
        "model": ErrorMessage,
        "title": "Service Temporarily Unavailable",
    },
}


class ObjectIdStr(str):
    """Data model for BSON ObjectId str."""

    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        try:
            ObjectId(v)
        except InvalidId:
            raise ValueError("invalid ObjectId str")
        return cls(v)

    def __str__(self) -> str:
        return super().__str__()

    def __repr__(self) -> str:
        return "ObjectIdStr(%s)" % self


class MACAddressStr(str):
    """Data model for MAC Address."""

    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not valid_mac(v):
            raise ValueError("invalid MAC format")
        return str(EUI(v, dialect=mac_eui48))

    def __str__(self) -> str:
        return super().__str__()

    def __repr__(self) -> str:
        return "MACAddressStr(%s)" % self


class SSH_Configs(BaseModel):
    user: str = Field(title="ssh_config user")
    password: str = Field(title="ssh config password")
    mgmt_ip: IPv4Address = Field(..., title="Management IP")
    provision_ip: IPv4Address = Field(..., title="Porvisioninng management IP")

    @validator("mgmt_ip", "provision_ip", pre=True)
    def empty_str_to_none(cls, v):
        if isinstance(v, str):
            if v == "":
                return None
            else:
                return v
        else:
            return v

    @validator("mgmt_ip", "provision_ip", pre=True)
    def validate_ip(cls, ip: str) -> str:
        try:
            IPv4Address(ip)
        except ValueError as e:
            log.msg(e)
            return HTTPException
        return ip


class Device_Config(BaseModel):
    id: Optional[ObjectIdStr] = Field(title="Device config ID", alias="_id")
    model_name: str = Field(..., title="Model's name")
    vendor: str = Field(..., title="CPE's vendor")
    short_code: str = Field(..., title="CPE Model's short code")
    firmware: str = Field(..., title="CPE's firmware")
    client: str = Field(..., title="CPE's client script")
    ssh_configs: SSH_Configs = Field(title="CPE's ssh config")
    created_on: Optional[datetime] = Field(title="created timestamp")
    updated_on: Optional[datetime] = Field(title="updated timestamp")
    extra: Optional[Extra] = Field(title="Extra field")

    class Config:
        extra = "allow"
        schema_extra = {
            "example": {
                "model_name": "FCGO",
                "vendor": "Frontiir",
                "short_code": "fcgo",
                "firmware": "",
                "client": "",
                "ssh_configs": {
                    "user": "root",
                    "password": "7890",
                    "mgmt_ip": "192.168.1.2",
                    "provision_ip": "192.168.100.1",
                },
            }
        }


class Device_ConfigList(BaseModel):
    device_config: List[Device_Config]


class Device_ConfigQueryParams(BaseModel):
    id: ObjectIdStr = Query(default=None)
    skip: Optional[int] = Query(default=0)
    limit: Optional[int] = Query(default=10)
    model_name: Optional[str] = Query(default=None)
    vendor: Optional[str] = Query(default=None)
    short_code: Optional[str] = Query(default=None)


class Status(Enum):
    Online = "online"
    Offline = "offline"
    Busy = "busy"


class ProvisionStatus(Enum):
    Success = "success"
    Failure = "failure"
    In_Progress = "in progress"
    Idle = "unknown"


class Terminal(BaseModel):
    id: Optional[ObjectIdStr] = Field(title="Terminal ID", alias="_id")
    tid: Optional[str] = Field(title="Terminal id")
    name: str = Field(..., title="Terminal name")
    number: str = Field(..., title="Terminal Number")
    mac: MACAddressStr = Field(..., title="MAC address")
    mgmt_ip: IPv4Address = Field(..., title="Management IP")
    product_model: str = Field(..., title="Product Model")
    rack: str = Field(..., title="Rack")
    location: str = Field(..., title="Region")
    api_key: Optional[str] = None
    status: Optional[Status] = Field(title="Status")
    task_status: Optional[ProvisionStatus] = Field(title="Provision Status")
    created_on: Optional[str] = Field(title="Created timestamp")
    updated_on: Optional[str] = Field(title="Updated timestamp")
    extra: Optional[Extra] = Field(title="Extra field")

    @validator("name", pre=True, always=True)
    def valid_name(cls, name):
        assert len(name) > 0, "Name shouldn't be empty"
        return name

    @validator("mgmt_ip", pre=True)
    def validate_ip(cls, ip: str) -> str:
        try:
            IPv4Address(ip)
        except ValueError as e:
            log.msg(e)
            return HTTPException
        return ip

    class Config:
        extra = "allow"
        schema_extra = {
            "example": {
                "name": "terminal1",
                "number": "terminal 1",
                "tid": "4309b0813916",
                "mac": "43:09:b0:81:39:16",
                "mgmt_ip": "172.16.255.20",
                "product_model": "mini pc-type1",
                "rack": "rack1",
                "location": "HRPN",
                "api_key": "8abc7Gkp",
                "status": "online",
                "task_status": "success",
            }
        }


class TerminalSearch(BaseModel):
    name: str
    tid: str


class TerminalSearchList(BaseModel):
    results: List[TerminalSearch]


class TerminalsList(BaseModel):
    terminals: List[Terminal]


class TerminalQueryParams(BaseModel):
    name: Optional[str] = Query(default=None)
    tid: Optional[str] = Query(default=None)
    skip: Optional[int] = Query(default=0)
    limit: Optional[int] = Query(default=50)


class Printers(BaseModel):
    id: Optional[ObjectIdStr] = Field(title="Printer ID", alias="_id")
    name: str = Field(..., title="Printer name")
    number: str = Field(..., title="Priner number")
    pid: Optional[str] = Field(title="Printer id")
    mac: str = Field(..., title="Mac address")
    ip_address: IPv4Address = Field(..., title="IP address")
    port: str = Field(..., title="Port address")
    model: str = Field(..., title="Printer model")
    location: str = Field(..., title="Print server location")
    status: Status = Field(title="Printer status")
    created_on: Optional[str] = Field(title="Created timestamp")
    updated_on: Optional[str] = Field(title="Updated timestamp")
    extra: Optional[Extra] = Field(title="Extra field")

    class Config:
        extra = "allow"
        schema_extra = {
            "example": {
                "name": "MR1XPS1231",
                "number": "Printer server 1",
                "pid": "00f0caef202e",
                "mac": "00:f0:ca:ef:20:2e",
                "ip_address": "172.24.61.231",
                "port": "8080",
                "model": "sc",
                "location": "MEPY",
                "status": "online",
                "created_timestamp": "",
                "updated_timestamp": "",
            }
        }


class PrinterList(BaseModel):
    printers: List[Printers]


class PrinterQueryParams(BaseModel):
    skip: Optional[int] = Query(default=0)
    limit: Optional[int] = Query(default=10)
    name: Optional[str] = Query(default=None)
    pid: Optional[str] = Query(default=None)


class ProvisionTask(BaseModel):
    id: Optional[ObjectIdStr] = Field(title="Provision Task ID", alias="_id")
    terminal: Optional[ObjectIdStr] = Field(..., title="Terminal ID")
    device_config: Optional[ObjectIdStr] = Field(..., title="Device Config ID")
    created_on: Optional[datetime] = Field(title="Created timestamp")
    updated_on: Optional[datetime] = Field(title="Updated timestamp")
    extra: Optional[Extra] = Field(title="Extra field")

    class Config:
        extra = "allow"
        schema_extra = {
            "example": {
                "id": "63a17d6fc6fc0639b7079ea2",
                "terminal": "6389ceb286532f2ca662f2e9",
                "device_config": "639c756f900d589b623db4e0",
            }
        }


class Tasklist(BaseModel):
    provision_tasks: List[ProvisionTask]


class TaskQueryParams(BaseModel):
    skip: Optional[int] = Query(default=0)
    limit: Optional[int] = Query(default=10)
    id: ObjectIdStr = Query(default=None)


class Operations(BaseModel):
    op: str = Field(..., title="Operation type")
    path: str = Field(..., title="Field name")
    value: Optional[Union[dict, str]] = Field(title="Value of the field")

    class Config:
        schema_extra = {"example": {"op": "add", "path": "/dummy", "value": "one"}}
