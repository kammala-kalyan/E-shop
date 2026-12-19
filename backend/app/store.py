"""File storage with the same four methods as FirestoreStore. Used by the tests
and the evaluation, so neither touches the real database."""
import json
import threading
from pathlib import Path


class LocalStore:
    def __init__(self, folder: Path):
        self.folder = folder
        self.folder.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()

    def _path(self, product_id: str) -> Path:
        if not product_id.isalnum():
            raise KeyError(product_id)
        return self.folder / f"{product_id}.json"

    def get(self, product_id: str) -> dict | None:
        try:
            with self.lock:
                return json.loads(self._path(product_id).read_text(encoding="utf-8"))
        except (FileNotFoundError, KeyError):
            return None

    def save(self, doc: dict) -> None:
        with self.lock:
            path = self._path(doc["id"])
            temp = path.with_suffix(".tmp")
            temp.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
            temp.replace(path)

    def update(self, product_id: str, **changes) -> None:
        with self.lock:
            doc = self.get(product_id)
            if doc is None:
                raise KeyError(product_id)
            doc.update(changes)
            self.save(doc)

    def list(self, status: str | None = None) -> list[dict]:
        with self.lock:
            docs = [json.loads(p.read_text(encoding="utf-8")) for p in self.folder.glob("*.json")]
        return sorted((d for d in docs if status in (None, d["status"])), key=lambda d: d["created_at"], reverse=True)
