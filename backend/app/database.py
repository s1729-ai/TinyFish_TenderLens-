"""MongoDB Atlas database layer with PyMongo and safe local JSON fallback."""
from __future__ import annotations

import json
import logging
import threading
from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from pymongo import MongoClient
from pymongo.errors import PyMongoError

from app.config import get_settings

logger = logging.getLogger("tenderlens.db")


class LocalCollection:
    """Thread-safe local JSON-persisted collection mirroring core PyMongo operations."""

    def __init__(self, name: str, store: "LocalJSONStore") -> None:
        self.name = name
        self.store = store

    def _matches(self, doc: Dict[str, Any], query: Dict[str, Any]) -> bool:
        if not query:
            return True
        for k, v in query.items():
            if k == "$or" and isinstance(v, list):
                if not any(self._matches(doc, sub) for sub in v):
                    return False
                continue
            val = doc.get(k)
            if isinstance(v, dict):
                if "$in" in v:
                    if val not in v["$in"]:
                        return False
                elif "$regex" in v:
                    import re

                    flags = re.IGNORECASE if "i" in v.get("$options", "") else 0
                    if val is None or not re.search(v["$regex"], str(val), flags):
                        return False
                elif "$ne" in v:
                    if val == v["$ne"]:
                        return False
                else:
                    if val != v:
                        return False
            else:
                if val != v:
                    return False
        return True

    def find_one(self, query: Optional[Dict[str, Any]] = None, projection: Optional[Dict[str, int]] = None) -> Optional[Dict[str, Any]]:
        docs = self.store.read_collection(self.name)
        for doc in docs:
            if self._matches(doc, query or {}):
                return deepcopy({k: v for k, v in doc.items() if k != "_id"})
        return None

    def find(self, query: Optional[Dict[str, Any]] = None, projection: Optional[Dict[str, int]] = None) -> List[Dict[str, Any]]:
        docs = self.store.read_collection(self.name)
        matched = [
            deepcopy({k: v for k, v in d.items() if k != "_id"})
            for d in docs
            if self._matches(d, query or {})
        ]
        return matched

    def insert_one(self, document: Dict[str, Any]) -> None:
        doc = deepcopy(document)
        doc.pop("_id", None)
        with self.store.lock:
            data = self.store.load()
            data.setdefault(self.name, []).append(doc)
            self.store.save(data)

    def update_one(self, query: Dict[str, Any], update: Dict[str, Any], upsert: bool = False) -> bool:
        with self.store.lock:
            data = self.store.load()
            col = data.setdefault(self.name, [])
            for idx, doc in enumerate(col):
                if self._matches(doc, query):
                    if "$set" in update:
                        doc.update(deepcopy(update["$set"]))
                    if "$push" in update:
                        for pk, pv in update["$push"].items():
                            doc.setdefault(pk, []).append(deepcopy(pv))
                    col[idx] = doc
                    self.store.save(data)
                    return True
            if upsert:
                new_doc = deepcopy(query)
                if "$set" in update:
                    new_doc.update(deepcopy(update["$set"]))
                col.append(new_doc)
                self.store.save(data)
                return True
        return False

    def delete_one(self, query: Dict[str, Any]) -> int:
        with self.store.lock:
            data = self.store.load()
            col = data.setdefault(self.name, [])
            for idx, doc in enumerate(col):
                if self._matches(doc, query):
                    col.pop(idx)
                    self.store.save(data)
                    return 1
        return 0

    def count_documents(self, query: Optional[Dict[str, Any]] = None) -> int:
        return len(self.find(query or {}))


class LocalJSONStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        if not self.path.exists():
            self.save({})

    def load(self) -> Dict[str, List[Dict[str, Any]]]:
        if not self.path.exists():
            return {}
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def save(self, data: Dict[str, List[Dict[str, Any]]]) -> None:
        self.path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

    def read_collection(self, name: str) -> List[Dict[str, Any]]:
        with self.lock:
            return self.load().get(name, [])


class DatabaseManager:
    """Manages MongoDB Atlas via PyMongo with automatic fallback to LocalJSONStore if unconfigured."""

    COLLECTION_NAMES = (
        "users",
        "tenders",
        "vendors",
        "compliance_reports",
        "agent_runs",
        "monitoring_alerts",
        "documents",
    )

    def __init__(self) -> None:
        self.client: Optional[MongoClient] = None
        self.mongo_db = None
        self.local_store: Optional[LocalJSONStore] = None
        self.mode: str = "uninitialized"
        self.connection_error: Optional[str] = None
        self.connect()

    def connect(self, custom_uri: Optional[str] = None) -> None:
        settings = get_settings()
        uri = (custom_uri if custom_uri is not None else settings.mongodb_uri).strip()
        if custom_uri is None and settings.storage_mode.strip().lower() == "temporary":
            self.client = None
            self.mongo_db = None
            self.local_store = LocalJSONStore(settings.resolved_local_db_path)
            self.mode = "temporary_storage"
            self.connection_error = None
            logger.info("Using temporary local JSON storage (%s)", settings.resolved_local_db_path)
            return

        if uri:
            try:
                client = MongoClient(uri, serverSelectionTimeoutMS=4000)
                client.admin.command("ping")
                self.client = client
                self.mongo_db = client[settings.mongodb_db_name]
                self.mode = "mongodb_atlas"
                self.connection_error = None
                self._ensure_indexes()
                logger.info("Connected to MongoDB Atlas (%s)", settings.mongodb_db_name)
                return
            except PyMongoError as exc:
                self.connection_error = str(exc)
                logger.warning("MongoDB connection failed (%s); falling back to temporary local JSON store.", exc)

        self.client = None
        self.mongo_db = None
        self.local_store = LocalJSONStore(settings.resolved_local_db_path)
        self.mode = "temporary_storage"
        if not uri:
            self.connection_error = None

    def _ensure_indexes(self) -> None:
        if self.mongo_db is None:
            return
        try:
            self.mongo_db["users"].create_index("email", unique=True)
            self.mongo_db["tenders"].create_index("tender_id", unique=True)
            self.mongo_db["vendors"].create_index("vendor_id", unique=True)
            self.mongo_db["compliance_reports"].create_index("report_id", unique=True)
            self.mongo_db["agent_runs"].create_index("run_id", unique=True)
        except PyMongoError as exc:
            logger.debug("Index creation note: %s", exc)

    def collection(self, name: str):
        if self.mode == "mongodb_atlas" and self.mongo_db is not None:
            return self.mongo_db[name]
        assert self.local_store is not None
        return LocalCollection(name, self.local_store)

    def find_all(self, name: str, query: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        col = self.collection(name)
        if self.mode == "mongodb_atlas":
            return list(col.find(query or {}, {"_id": 0}))
        return col.find(query or {})

    def find_one(self, name: str, query: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        col = self.collection(name)
        if self.mode == "mongodb_atlas":
            return col.find_one(query, {"_id": 0})
        return col.find_one(query)

    def upsert_one(self, name: str, key_filter: Dict[str, Any], document: Dict[str, Any]) -> None:
        col = self.collection(name)
        clean_doc = deepcopy(document)
        clean_doc.pop("_id", None)
        col.update_one(key_filter, {"$set": clean_doc}, upsert=True)

    def insert_one(self, name: str, document: Dict[str, Any]) -> None:
        col = self.collection(name)
        clean_doc = deepcopy(document)
        clean_doc.pop("_id", None)
        col.insert_one(clean_doc)

    def delete_one(self, name: str, query: Dict[str, Any]) -> int:
        res = self.collection(name).delete_one(query)
        return res if isinstance(res, int) else res.deleted_count


_db_manager: Optional[DatabaseManager] = None


def get_db() -> DatabaseManager:
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager
