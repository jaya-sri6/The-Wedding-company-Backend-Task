from typing import Optional
from bson import ObjectId
from datetime import datetime
import bcrypt

from . import db

# Bcrypt cost factor (higher = slower but more secure)
BCRYPT_COST = 10


def hash_password(password: str) -> str:
    """Hash password using bcrypt."""
    return bcrypt.hashpw(password[:72].encode(), bcrypt.gensalt(rounds=BCRYPT_COST)).decode()


def verify_password(password: str, password_hash: str) -> bool:
    """Verify password against bcrypt hash."""
    try:
        return bcrypt.checkpw(password[:72].encode(), password_hash.encode())
    except Exception:
        return False


class OrganizationService:
    def __init__(self, master_collection):
        # master_collection is the sync pymongo collection used to store org metadata
        self.master = master_collection

    def create_organization(self, organization_name: str, email: str, password: str) -> dict:
        # ensure unique org
        existing = self.master.find_one({"organization_name": organization_name})
        if existing:
            raise ValueError("organization already exists")

        collection_name = db.sanitize_org_name(organization_name)

        # create tenant collection
        tenants_db = db.tenants_db
        if collection_name not in tenants_db.list_collection_names():
            tenants_db.create_collection(collection_name)

        password_hash = hash_password(password)

        org_doc = {
            "organization_name": organization_name,
            "collection_name": collection_name,
            "admin": {"email": email, "password_hash": password_hash},
            "connection": {"db": tenants_db.name},
            "created_at": datetime.utcnow(),
        }

        res = self.master.insert_one(org_doc)
        org_doc["_id"] = res.inserted_id
        return org_doc

    def get_organization(self, organization_name: str) -> Optional[dict]:
        return self.master.find_one({"organization_name": organization_name})

    def authenticate_admin(self, email: str, password: str) -> Optional[dict]:
        org = self.master.find_one({"admin.email": email})
        if not org:
            return None
        pwd_hash = org.get("admin", {}).get("password_hash")
        if not pwd_hash:
            return None
        if not verify_password(password, pwd_hash):
            return None
        return org

    def delete_organization(self, organization_name: str) -> bool:
        org = self.master.find_one({"organization_name": organization_name})
        if not org:
            return False
        collection_name = org["collection_name"]
        # drop tenant collection
        tenants_db = db.tenants_db
        if collection_name in tenants_db.list_collection_names():
            tenants_db.drop_collection(collection_name)
        # remove master record
        self.master.delete_one({"_id": org["_id"]})
        return True

    def update_organization(self, organization_name: str, new_organization_name: Optional[str] = None, email: Optional[str] = None, password: Optional[str] = None) -> Optional[dict]:
        org = self.master.find_one({"organization_name": organization_name})
        if not org:
            return None

        update_fields = {}

        # handle rename
        if new_organization_name:
            # check does not already exist
            exists = self.master.find_one({"organization_name": new_organization_name})
            if exists:
                raise ValueError("new organization name already exists")
            old_collection = org["collection_name"]
            new_collection = db.sanitize_org_name(new_organization_name)

            tenants_db = db.tenants_db
            # create new collection
            if new_collection not in tenants_db.list_collection_names():
                tenants_db.create_collection(new_collection)

            # copy data from old to new (best effort)
            if old_collection in tenants_db.list_collection_names():
                old_col = tenants_db[old_collection]
                new_col = tenants_db[new_collection]
                docs = list(old_col.find({}))
                for d in docs:
                    d.pop("_id", None)
                if docs:
                    new_col.insert_many(docs)
                # optionally drop old collection
                tenants_db.drop_collection(old_collection)

            update_fields["organization_name"] = new_organization_name
            update_fields["collection_name"] = new_collection

        # handle admin update
        admin_update = {}
        if email:
            admin_update["admin.email"] = email
        if password:
            admin_update["admin.password_hash"] = hash_password(password)

        if admin_update:
            self.master.update_one({"_id": org["_id"]}, {"$set": admin_update})

        if update_fields:
            self.master.update_one({"_id": org["_id"]}, {"$set": update_fields})

        return self.master.find_one({"_id": org["_id"]})
