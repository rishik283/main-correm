from collections import defaultdict
from pymongo import MongoClient
from app.core.config import settings
from sqlalchemy.orm import declarative_base

Base = declarative_base()



class MemoryStore:
    def __init__(self):
        self.collections = defaultdict(list)
        self.counters = defaultdict(int)

    def next_id(self, name: str) -> int:
        self.counters[name] += 1
        return self.counters[name]

    def insert_one(self, name: str, document: dict):
        document = dict(document)
        document.setdefault("id", self.next_id(name))
        self.collections[name].append(document)
        return document

    def find_one(self, name: str, query: dict | None = None):
        query = query or {}
        for document in self.collections[name]:
            if all(document.get(key) == value for key, value in query.items()):
                return dict(document)
        return None

    def find(self, name: str, query: dict | None = None):
        query = query or {}
        return [dict(document) for document in self.collections[name] if all(document.get(key) == value for key, value in query.items())]

    def update_one(self, name: str, query: dict, update: dict):
        for document in self.collections[name]:
            if all(document.get(key) == value for key, value in query.items()):
                document.update(update)
                return dict(document)
        return None

    def delete_one(self, name: str, query: dict):
        for index, document in enumerate(self.collections[name]):
            if all(document.get(key) == value for key, value in query.items()):
                del self.collections[name][index]
                return True
        return False

    def count(self, name: str, query: dict | None = None):
        return len(self.find(name, query))


class DatabaseAdapter:
    def __init__(self):
        self.client = None
        self.db = None
        self.memory = MemoryStore()
        self._counters = defaultdict(int)
        try:
            self.client = MongoClient(settings.mongo_uri, serverSelectionTimeoutMS=3000)
            self.client.admin.command("ping")
            self.db = self.client[settings.database_name]
        except Exception:
            self.db = None

    def _next_id(self, name: str) -> int:
        self._counters[name] += 1
        return self._counters[name]

    def insert_one(self, name: str, document: dict):
        document = dict(document)
        document.setdefault("id", self._next_id(name))
        if self.db is not None:
            result = self.db[name].insert_one(document)
            document["_id"] = result.inserted_id
            return document
        return self.memory.insert_one(name, document)

    def find_one(self, name: str, query: dict | None = None):
        if self.db is not None:
            document = self.db[name].find_one(query or {})
            return dict(document) if document else None
        return self.memory.find_one(name, query)

    def find(self, name: str, query: dict | None = None):
        if self.db is not None:
            documents = self.db[name].find(query or {})
            return [dict(document) for document in documents]
        return self.memory.find(name, query)

    def update_one(self, name: str, query: dict, update: dict):
        if self.db is not None:
            self.db[name].update_one(query, {"$set": update})
            return self.find_one(name, query)
        return self.memory.update_one(name, query, update)

    def delete_one(self, name: str, query: dict):
        if self.db is not None:
            result = self.db[name].delete_one(query)
            return result.deleted_count > 0
        return self.memory.delete_one(name, query)

    def init(self):
        if self.db is not None:
            self.db["users"].create_index("email", unique=True)
            self.db["documents"].create_index("id")
            self.db["parsed_reports"].create_index("document_id", unique=True)
            self.db["audit_logs"].create_index("document_id")


adapter = DatabaseAdapter()


def get_db():
    return adapter


def init_db():
    adapter.init()
