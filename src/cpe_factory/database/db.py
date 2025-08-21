from __future__ import annotations

from abc import ABC, abstractclassmethod, abstractmethod, abstractproperty
from typing import Any, ClassVar, Dict, List, Optional

import structlog
from bson.objectid import ObjectId
from fastapi import HTTPException
from motor.motor_asyncio import (
    AsyncIOMotorClient,
    AsyncIOMotorCollection,
    AsyncIOMotorCursor,
    AsyncIOMotorDatabase,
)
from pymongo.errors import ServerSelectionTimeoutError

from ..config import Settings, get_settings
from ..models import Device_Config, Terminal

log = structlog.get_logger()
settings: Settings = get_settings()


def get_db(db_uri: str) -> AsyncIOMotorDatabase:
    """Get asyncio database connection."""
    dbc: AsyncIOMotorClient = AsyncIOMotorClient(db_uri)
    return dbc.get_database()


DB = get_db(
    f"mongodb://" f"{settings.db_host}:{settings.db_port}/" f"{settings.db_name}"
)


class MongoMotorCollection(ABC):
    @abstractclassmethod
    def initialize(cls, db: AsyncIOMotorDatabase) -> None:
        pass

    @abstractclassmethod
    async def find_one(cls, *args: Any, **kwargs: Any) -> Any:
        pass


class AbstractMotorDocument(ABC):
    @abstractproperty
    def collection_name(self) -> str:
        pass

    @abstractproperty
    def object_id(self) -> Optional[ObjectId]:
        pass

    @abstractmethod
    def initialize(cls, db: AsyncIOMotorDatabase) -> None:
        pass

    @abstractmethod
    async def find(
        cls,
        query_filter: Optional[Dict[str, Any]] = {},
        projection: Optional[Dict[str, Any]] = None,
        skip: Optional[int] = 0,
        limit: Optional[int] = 0,
    ) -> List[Any]:
        pass

    @abstractmethod
    async def from_db(
        cls, attr_name: str, attr_value: Any
    ) -> Optional[Terminalcollection]:
        pass


class Terminalcollection(AbstractMotorDocument):
    __collection_name__: ClassVar[str] = "terminal_info"
    __db_collection__: ClassVar[AsyncIOMotorCollection]

    @classmethod
    def initialize(
        cls, db: AsyncIOMotorDatabase, collection_name: Optional[str] = None
    ) -> None:
        if collection_name:
            cls.__collection_name__ = collection_name
        cls.__db_collection__ = db[cls.__collection_name__]

    @classmethod
    async def find(
        cls,
        query_filter: Optional[Dict[str, Any]] = {},
        projection: Optional[Dict[str, Any]] = None,
        skip: Optional[int] = 0,
        limit: Optional[int] = 0,
    ) -> List[Terminal]:
        docs: List[Terminal] = []
        db_cursor: AsyncIOMotorCursor = DB.terminal_info.find(
            query_filter, projection, skip, limit
        )
        try:
            async for doc in db_cursor:
                docs.append(doc)
            return docs
        except ServerSelectionTimeoutError as e:
            log.msg(e)
        raise HTTPException(500, "Failed to connect MongoDB.")

    @classmethod
    async def project(cls, _=None):
        docs = []
        condition = {"name": 1, "tid": 1, "location": 1, "rack": 1, "_id": 0}
        db_cursor: AsyncIOMotorCursor = DB.terminal_info.find({}, condition)

        try:
            async for doc in db_cursor:
                docs.append(doc)
            return docs
        except ServerSelectionTimeoutError as e:
            log.msg(e)
        raise HTTPException(500, "Failed to connect MongoDB.")

    @classmethod
    async def insert(cls, data):
        new_terminal = DB.terminal_info.insert_one(data)
        try:
            return await new_terminal
        except ServerSelectionTimeoutError as e:
            log.msg(e)
        raise HTTPException(500, "Failed to connect MongoDB.")

    @classmethod
    async def find_one(cls, **kwargs):
        try:
            return await DB.terminal_info.find_one(kwargs)
        except ServerSelectionTimeoutError as e:
            log.msg(e)
        raise HTTPException(500, "Failed to connect MongoDB.")

    @classmethod
    async def update_remove(cls, tid: str, data: dict, field: str):
        condition = {"tid": tid}
        entry = {"$unset": {field: ""}, "$set": data}
        return await DB.terminal_info.update_one(condition, entry)

    @classmethod
    async def update_patch(cls, tid: str, data: dict):
        condition = {"tid": tid}
        entry2 = {"$set": data}
        return await DB.terminal_info.update_one(condition, entry2)

    @classmethod
    async def delete(cls, tid):
        try:
            return await DB.terminal_info.delete_one(dict(tid=tid))
        except ServerSelectionTimeoutError as e:
            log.msg(e)
        raise HTTPException(500, "Failed to connect MongoDB.")


class Device_ConfigCollection(MongoMotorCollection):
    __collection_name__: ClassVar[str] = "device_config"
    __db_collection__: ClassVar[AsyncIOMotorCollection]

    @classmethod
    def initialize(
        cls, db: AsyncIOMotorDatabase, collection_name: Optional[str] = None
    ) -> None:
        if collection_name:
            cls.__collection_name__ = collection_name
        cls.__db_collection__ = db[cls.__collection_name__]

    @classmethod
    async def find(
        cls,
        query_filter: Optional[Dict[str, Any]] = {},
        projection: Optional[Dict[str, Any]] = None,
        skip: Optional[int] = 0,
        limit: Optional[int] = 0,
    ) -> List[Device_Config]:
        docs: List[Device_Config] = []
        db_cursor: AsyncIOMotorCursor = DB.device_config.find(
            query_filter, projection, skip, limit
        )
        try:
            async for doc in db_cursor:
                docs.append(doc)
            return docs
        except ServerSelectionTimeoutError as e:
            log.msg(e)
        raise HTTPException(500, "Failed to connect MongoDB.")

    @classmethod
    async def find_one(cls, **kwargs):
        try:
            return await DB.device_config.find_one(kwargs)
        except ServerSelectionTimeoutError as e:
            log.msg(e)
        raise HTTPException(500, "Failed to connect MongoDB.")

    @classmethod
    async def insert_one(cls, data):
        new_cpe_model = DB.device_config.insert_one(data)
        try:
            return await new_cpe_model
        except ServerSelectionTimeoutError as e:
            log.msg(e)
        raise HTTPException(500, "Failed to connect MongoDB.")

    @classmethod
    async def update_one(cls, id: str, data: dict, field=None):
        condition = {"_id": ObjectId(id)}
        if field is None:
            entry = {"$set": data}
            try:
                return await DB.device_config.update_one(condition, entry)
            except ServerSelectionTimeoutError as e:
                log.msg(e)
            raise HTTPException(500, "Failed to connect MongoDB.")
        else:
            entry2 = {"$unset": {field: ""}, "$set": data}
            try:
                return await DB.device_config.update_one(condition, entry2)
            except ServerSelectionTimeoutError as e:
                log.msg(e)
            raise HTTPException(500, "Failed to connect MongoDB.")

    @classmethod
    async def delete_one(cls, id):
        try:
            return await DB.device_config.delete_one(dict(_id=ObjectId(id)))
        except ServerSelectionTimeoutError as e:
            log.msg(e)
        raise HTTPException(500, "Failed to connect MongoDB.")


class PrinterCollection(MongoMotorCollection):
    __collection_name__: ClassVar[str] = "printer"
    __db_collection__: ClassVar[AsyncIOMotorCollection] = None

    @classmethod
    def initialize(
        cls, db: AsyncIOMotorDatabase, collection_name: Optional[str] = None
    ) -> None:
        if collection_name:
            cls.__collection_name__ = collection_name
        cls.__db_collection__ = db[cls.__collection_name__]

    @classmethod
    async def find(
        cls,
        query_filter: Optional[Dict[str, Any]] = {},
        projection: Optional[Dict[str, Any]] = None,
        skip: Optional[int] = 0,
        limit: Optional[int] = 0,
    ) -> List[PrinterCollection]:
        docs: List[PrinterCollection] = []
        db_cursor: AsyncIOMotorCursor = DB.printer.find(
            query_filter, projection, skip, limit
        )

        async for doc in db_cursor:
            docs.append(doc)
        return docs

    @classmethod
    async def find_one(cls, **kwargs):
        try:
            return await DB.printer.find_one(kwargs)
        except ServerSelectionTimeoutError as e:
            log.msg(e)
        raise HTTPException(500, "Failed to connect MongoDB.")

    @classmethod
    async def insert_one(cls, data):
        new_printer = DB.printer.insert_one(data)
        try:
            return await new_printer
        except ServerSelectionTimeoutError as e:
            log.msg(e)
        raise HTTPException(500, "Failed to connect MongoDB.")

    @classmethod
    async def update_one(cls, pid: str, data: dict, field=None):
        condition = {"pid": pid}
        if field is None:
            entry = {"$set": data}
            try:
                return await DB.printer.update_one(condition, entry)
            except ServerSelectionTimeoutError as e:
                log.msg(e)
            raise HTTPException(500, "Failed to connect MongoDB.")
        else:
            entry2 = {"$unset": {field: ""}, "$set": data}
            try:
                return await DB.printer.update_one(condition, entry2)
            except ServerSelectionTimeoutError as e:
                log.msg(e)
            raise HTTPException(500, "Failed to connect MongoDB.")

    @classmethod
    async def delete_one(cls, pid):
        try:
            return await DB.printer.delete_one(dict(pid=pid))
        except ServerSelectionTimeoutError as e:
            log.msg(e)
        raise HTTPException(500, "Failed to connect MongoDB.")


class ProvisionTaskCollection(MongoMotorCollection):
    __collection_name__: ClassVar[str] = "provision_task"
    __db_collection__: ClassVar[AsyncIOMotorCollection] = None

    @classmethod
    def initialize(
        cls, db: AsyncIOMotorDatabase, collection_name: Optional[str] = None
    ) -> None:
        if collection_name:
            cls.__collection_name__ = collection_name
        cls.__db_collection__ = db[cls.__collection_name__]

    @classmethod
    async def find(
        cls,
        query_filter: Optional[Dict[str, Any]] = {},
        projection: Optional[Dict[str, Any]] = None,
        skip: Optional[int] = 0,
        limit: Optional[int] = 0,
    ) -> List[ProvisionTaskCollection]:
        docs: List[ProvisionTaskCollection] = []
        db_cursor: AsyncIOMotorCursor = DB.provision_task.find(
            query_filter, projection, skip, limit
        )

        async for doc in db_cursor:
            docs.append(doc)
        return docs

    @classmethod
    async def find_one(cls, **kwargs):
        try:
            return await DB.provision_task.find_one(kwargs)
        except ServerSelectionTimeoutError as e:
            log.msg(e)
        raise HTTPException(500, "Failed to connect MongoDB.")

    @classmethod
    async def insert_one(cls, data):
        new_task = DB.provision_task.insert_one(data)
        try:
            return await new_task
        except ServerSelectionTimeoutError as e:
            log.msg(e)
        raise HTTPException(500, "Failed to connect MongoDB.")

    @classmethod
    async def update_one(cls, id: str, patched: dict, field=None):
        condition = {"_id": ObjectId(id)}
        if field is None:
            entry = {"$set": patched}
            return await DB.provision_task.update_one(condition, entry)
        else:
            entry2 = {"$unset": {field: ""}, "$set": patched}
            return await DB.provision_task.update_one(condition, entry2)

    @classmethod
    async def delete_one(cls, id):
        try:
            return await DB.provision_task.delete_one(dict(_id=ObjectId(id)))
        except ServerSelectionTimeoutError as e:
            log.msg(e)
        raise HTTPException(500, "Failed to connect MongoDB.")


def init_db():
    Terminalcollection.initialize(DB)
    Device_ConfigCollection.initialize(DB)
    PrinterCollection.initialize(DB)
    ProvisionTaskCollection.initialize(DB)
