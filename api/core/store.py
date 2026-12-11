"""Data access: Azure Storage Tables for records, Blobs for files, a Queue for analysis jobs.

Two backends with the same interface:
- AzureStore: Azure Storage (managed identity in Azure, or a connection string for Azurite).
- LocalStore: JSON files on disk, used only by the tests and the local dev server.
"""
import base64
import json
import os
import threading
from typing import Iterable, Optional

from .config import settings

TABLES = ["Applications", "Reviews", "Audit", "Users", "Runs"]


def _table_name(name: str) -> str:
    # Table names: alphanumeric, 3-63 chars, start with a letter.
    return f"{settings.table_prefix}{name}"


class AzureStore:
    def __init__(self):
        from azure.data.tables import TableServiceClient
        from azure.storage.blob import BlobServiceClient
        from azure.storage.queue import QueueClient, TextBase64EncodePolicy

        if settings.storage_connection_string:
            cs = settings.storage_connection_string
            self.tables = TableServiceClient.from_connection_string(cs)
            self.blobs = BlobServiceClient.from_connection_string(cs)
            self.queue = QueueClient.from_connection_string(cs, settings.queue_name, message_encode_policy=TextBase64EncodePolicy())
        else:
            from azure.identity import DefaultAzureCredential

            cred = DefaultAzureCredential()
            acct = settings.storage_account_name
            self.tables = TableServiceClient(endpoint=f"https://{acct}.table.core.windows.net", credential=cred)
            self.blobs = BlobServiceClient(account_url=f"https://{acct}.blob.core.windows.net", credential=cred)
            self.queue = QueueClient(account_url=f"https://{acct}.queue.core.windows.net", queue_name=settings.queue_name,
                                     credential=cred, message_encode_policy=TextBase64EncodePolicy())
        self._ready = False
        self._lock = threading.Lock()

    def _ensure(self):
        if self._ready:
            return
        with self._lock:
            if self._ready:
                return
            from azure.core.exceptions import ResourceExistsError
            for t in TABLES:
                try:
                    self.tables.create_table_if_not_exists(_table_name(t))
                except ResourceExistsError:
                    pass
            try:
                self.blobs.create_container(settings.blob_container)
            except ResourceExistsError:
                pass
            try:
                self.queue.create_queue()
            except ResourceExistsError:
                pass
            self._ready = True

    # ---- tables ----
    def upsert(self, table: str, entity: dict):
        self._ensure()
        self.tables.get_table_client(_table_name(table)).upsert_entity(_flatten(entity))

    def get(self, table: str, pk: str, rk: str) -> Optional[dict]:
        self._ensure()
        from azure.core.exceptions import ResourceNotFoundError
        try:
            e = self.tables.get_table_client(_table_name(table)).get_entity(pk, rk)
            return _unflatten(dict(e))
        except ResourceNotFoundError:
            return None

    def query(self, table: str, pk: str) -> list:
        self._ensure()
        tc = self.tables.get_table_client(_table_name(table))
        safe = pk.replace("'", "''")
        return [_unflatten(dict(e)) for e in tc.query_entities(f"PartitionKey eq '{safe}'")]

    def delete(self, table: str, pk: str, rk: str):
        self._ensure()
        self.tables.get_table_client(_table_name(table)).delete_entity(pk, rk)

    # ---- blobs ----
    def put_blob(self, path: str, data: bytes, content_type: str = "application/octet-stream"):
        self._ensure()
        from azure.storage.blob import ContentSettings
        self.blobs.get_blob_client(settings.blob_container, path).upload_blob(
            data, overwrite=True, content_settings=ContentSettings(content_type=content_type))

    def get_blob(self, path: str) -> Optional[bytes]:
        self._ensure()
        from azure.core.exceptions import ResourceNotFoundError
        try:
            return self.blobs.get_blob_client(settings.blob_container, path).download_blob().readall()
        except ResourceNotFoundError:
            return None

    def list_blobs(self, prefix: str) -> list:
        self._ensure()
        cc = self.blobs.get_container_client(settings.blob_container)
        return [{"name": b.name, "size": b.size} for b in cc.list_blobs(name_starts_with=prefix)]

    # ---- queue ----
    def enqueue(self, message: dict):
        self._ensure()
        self.queue.send_message(json.dumps(message))


class LocalStore:
    """File-backed store for tests and the dev server. Not for production."""

    def __init__(self, root: str):
        self.root = root
        self._lock = threading.RLock()
        os.makedirs(os.path.join(root, "tables"), exist_ok=True)
        os.makedirs(os.path.join(root, "blobs"), exist_ok=True)
        self.queued = []

    def _tpath(self, table):
        return os.path.join(self.root, "tables", f"{table}.json")

    def _load(self, table) -> dict:
        p = self._tpath(table)
        if not os.path.exists(p):
            return {}
        with open(p, encoding="utf-8") as f:
            return json.load(f)

    def _save(self, table, data):
        p = self._tpath(table)
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1)
        os.replace(tmp, p)

    def upsert(self, table, entity):
        with self._lock:
            d = self._load(table)
            key = f"{entity['PartitionKey']}|{entity['RowKey']}"
            merged = dict(d.get(key, {}))
            merged.update(json.loads(json.dumps(entity, default=str)))
            d[key] = merged
            self._save(table, d)

    def get(self, table, pk, rk):
        with self._lock:
            return self._load(table).get(f"{pk}|{rk}")

    def query(self, table, pk):
        with self._lock:
            return [v for v in self._load(table).values() if v.get("PartitionKey") == pk]

    def delete(self, table, pk, rk):
        with self._lock:
            d = self._load(table)
            d.pop(f"{pk}|{rk}", None)
            self._save(table, d)

    def _bpath(self, path):
        full = os.path.normpath(os.path.join(self.root, "blobs", path))
        if not full.startswith(os.path.normpath(os.path.join(self.root, "blobs"))):
            raise ValueError("bad path")
        return full

    def put_blob(self, path, data, content_type="application/octet-stream"):
        p = self._bpath(path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(data)

    def get_blob(self, path):
        p = self._bpath(path)
        if not os.path.exists(p):
            return None
        with open(p, "rb") as f:
            return f.read()

    def list_blobs(self, prefix):
        base = os.path.join(self.root, "blobs")
        out = []
        for dirpath, _, files in os.walk(base):
            for fn in files:
                rel = os.path.relpath(os.path.join(dirpath, fn), base).replace(os.sep, "/")
                if rel.startswith(prefix):
                    out.append({"name": rel, "size": os.path.getsize(os.path.join(dirpath, fn))})
        return sorted(out, key=lambda b: b["name"])

    def enqueue(self, message):
        self.queued.append(message)


# Azure Tables cannot store nested objects or lists, so those are JSON-encoded into "<name>__json" properties.
def _flatten(entity: dict) -> dict:
    out = {}
    for k, v in entity.items():
        if isinstance(v, (dict, list)):
            out[k + "__json"] = json.dumps(v)
        elif v is None:
            continue
        else:
            out[k] = v
    return out


def _unflatten(entity: dict) -> dict:
    out = {}
    for k, v in entity.items():
        if k.endswith("__json"):
            out[k[:-6]] = json.loads(v)
        else:
            out[k] = v
    return out


_store = None
_store_lock = threading.Lock()


def get_store():
    global _store
    if _store is None:
        with _store_lock:
            if _store is None:
                if settings.storage_mode == "local":
                    _store = LocalStore(settings.local_data_dir)
                else:
                    _store = AzureStore()
    return _store


def set_store(store):
    """Tests inject a store here."""
    global _store
    _store = store


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")
