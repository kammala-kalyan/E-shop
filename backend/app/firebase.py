"""Firebase: Firestore storage and admin login checks."""
import json
import os

import firebase_admin
from fastapi import Header, HTTPException
from firebase_admin import auth, credentials, firestore
from google.cloud.firestore_v1.base_query import FieldFilter

from . import config


def init_firebase():
    if firebase_admin._apps:
        return firebase_admin.get_app()
    options = {"projectId": config.FIREBASE_PROJECT_ID} if config.FIREBASE_PROJECT_ID else None
    if os.getenv("FIRESTORE_EMULATOR_HOST"):
        from google.auth.credentials import AnonymousCredentials

        class Emulator(credentials.Base):
            def get_credential(self):
                return AnonymousCredentials()
        return firebase_admin.initialize_app(Emulator(), options)
    raw = os.getenv("FIREBASE_SERVICE_ACCOUNT")  # the JSON itself, for hosting
    cred = credentials.Certificate(json.loads(raw) if raw else str(config.BACKEND_DIR / "serviceAccount.json"))
    return firebase_admin.initialize_app(cred, options)


class FirestoreStore:
    def __init__(self):
        init_firebase()
        self.products = firestore.client().collection("products")

    def get(self, product_id: str) -> dict | None:
        if not product_id.isalnum():
            return None
        return self.products.document(product_id).get().to_dict()

    def save(self, doc: dict) -> None:
        self.products.document(doc["id"]).set(doc)

    def update(self, product_id: str, **changes) -> None:
        self.products.document(product_id).update(changes)

    def list(self, status: str | None = None) -> list[dict]:
        query = self.products.where(filter=FieldFilter("status", "==", status)) if status else self.products
        return sorted((d.to_dict() for d in query.stream()), key=lambda d: d["created_at"], reverse=True)


def require_admin(authorization: str = Header("")) -> dict:
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(401, "Please sign in")
    try:
        user = auth.verify_id_token(token)
    except Exception:
        raise HTTPException(401, "Your sign-in has expired. Please sign in again")
    if user.get("admin") is not True:
        raise HTTPException(403, "This account is not an admin")
    return user
