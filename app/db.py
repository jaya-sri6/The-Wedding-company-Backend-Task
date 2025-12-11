import os
from pymongo import MongoClient


MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
_client = MongoClient(MONGO_URI)

# Master DB holds organization metadata and admin credentials
master_db = _client[os.getenv("MASTER_DB", "master_db")]

# Tenants DB holds tenant collections (dynamic collections)
tenants_db = _client[os.getenv("TENANTS_DB", "tenants_db")]


def get_tenant_collection(collection_name: str):
    return tenants_db[collection_name]


def sanitize_org_name(name: str) -> str:
    # lowercase, replace spaces with underscore, keep alnum and underscore
    cleaned = "".join([c if c.isalnum() or c == '_' else '_' for c in name.strip().lower()])
    return f"org_{cleaned}"
