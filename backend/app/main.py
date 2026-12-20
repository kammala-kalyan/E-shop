import sqlite3
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from langgraph.checkpoint.sqlite import SqliteSaver
from pydantic import BaseModel, Field

from . import config
from .chatbot import ask
from .firebase import FirestoreStore, require_admin
from .graph import build_graph
from .intake import ALIASES, IntakeError
from .llm import GeminiLLM, LLMError
from .prompts import TONES
from .schemas import form_schema, load_facts
from .service import ProductService, product_card, product_page


@asynccontextmanager
async def lifespan(app: FastAPI):
    store = FirestoreStore()
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    # Checkpoints let a paused human review continue after a restart.
    connection = sqlite3.connect(config.DATA_DIR / "checkpoints.db", check_same_thread=False)
    app.state.llm = GeminiLLM()
    app.state.service = ProductService(store, build_graph(app.state.llm, SqliteSaver(connection)))
    threading.Thread(target=app.state.service.resume_unfinished, daemon=True).start()
    yield
    connection.close()


app = FastAPI(title="E-Shop API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=config.FRONTEND_URLS,
                   allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type"])
admin = APIRouter(prefix="/admin", dependencies=[Depends(require_admin)])


class RateLimit:
    """Protects the free Gemini quota: at most `limit` calls per key per minute."""

    def __init__(self, limit: int):
        self.limit, self.calls, self.lock = limit, defaultdict(deque), threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        with self.lock:
            for k in [k for k, q in self.calls.items() if not q or now - q[-1] > 60]:
                del self.calls[k]
            recent = self.calls[key]
            while recent and now - recent[0] > 60:
                recent.popleft()
            if len(recent) >= self.limit:
                return False
            recent.append(now)
            return True


per_visitor, everyone = RateLimit(8), RateLimit(40)


class CreateRequest(BaseModel):
    product: dict
    settings: dict | None = None


class ReviewRequest(BaseModel):
    decision: Literal["approve", "reject"]


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


def _doc(request: Request, product_id: str) -> dict:
    doc = request.app.state.service.store.get(product_id)
    if doc is None:
        raise HTTPException(404, "Product not found")
    return doc


def _published(request: Request, product_id: str) -> dict:
    doc = _doc(request, product_id)
    if doc["status"] != "published":
        raise HTTPException(404, "Product not found")
    return doc


# ---------- Admin (every route needs an admin sign-in) ----------

@admin.get("/schema")
def get_schema():
    """The common fields, their other names and some tones to suggest, so the form builds itself."""
    return {"fields": form_schema(), "aliases": ALIASES, "tones": list(TONES)}


@admin.post("/products", status_code=202)
def create_product(body: CreateRequest, request: Request, tasks: BackgroundTasks):
    service = request.app.state.service
    try:
        doc = service.create(body.product, body.settings)
    except IntakeError as exc:
        raise HTTPException(422, {"errors": exc.errors, "removed": exc.removed})
    tasks.add_task(service.generate, doc["id"])
    return {"id": doc["id"], "status": doc["status"], "removed": doc["injection_log"]}


@admin.get("/products")
def admin_list(request: Request):
    return [{"id": d["id"], "name": d["product"]["name"], "status": d["status"]}
            for d in request.app.state.service.store.list()]


@admin.get("/products/{product_id}")
def admin_get(product_id: str, request: Request):
    doc = _doc(request, product_id)
    return {**doc, "preview": product_page(doc)}


@admin.post("/products/{product_id}/review", status_code=202)
def review(product_id: str, body: ReviewRequest, request: Request, tasks: BackgroundTasks):
    if _doc(request, product_id)["status"] != "needs_review":
        raise HTTPException(409, "This product is not waiting for review")
    service = request.app.state.service
    service.store.update(product_id, status="generating")
    tasks.add_task(service.resume_review, product_id, body.decision)
    return {"status": "generating"}


@admin.post("/products/{product_id}/retry", status_code=202)
def retry(product_id: str, request: Request, tasks: BackgroundTasks):
    if _doc(request, product_id)["status"] != "failed":
        raise HTTPException(409, "Only failed products can be retried")
    service = request.app.state.service
    service.store.update(product_id, status="generating", error=None)
    tasks.add_task(service.retry, product_id)
    return {"status": "generating"}


# ---------- Shopper ----------

@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/products")
def list_products(request: Request):
    return [product_card(doc) for doc in request.app.state.service.store.list("published")]


@app.get("/products/{product_id}")
def get_product(product_id: str, request: Request):
    return product_page(_published(request, product_id))


@app.post("/products/{product_id}/chat")
def chat(product_id: str, body: ChatRequest, request: Request):
    visitor = request.client.host if request.client else "unknown"
    if not per_visitor.allow(visitor) or not everyone.allow("all"):
        raise HTTPException(429, "Too many questions. Please wait a minute.")
    facts = load_facts(_published(request, product_id))
    try:
        return ask(request.app.state.llm, facts, body.question)
    except LLMError:
        raise HTTPException(503, "The assistant is busy. Please try again in a minute.")


app.include_router(admin)
