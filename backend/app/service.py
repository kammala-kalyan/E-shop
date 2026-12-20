"""Connects the API, the workflow and the storage."""
import logging
import uuid
from datetime import datetime, timezone

from langgraph.types import Command

from .graph import initial_state, rendered_content
from .intake import validate_input
from .schemas import Fact, build_facts, load_facts

log = logging.getLogger(__name__)


class ProductService:
    def __init__(self, store, graph):
        self.store, self.graph = store, graph

    def create(self, product: dict, settings: dict | None) -> dict:
        parsed, parsed_settings, removed = validate_input(product, settings)
        facts = build_facts(parsed)
        doc = {
            "id": uuid.uuid4().hex, "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "generating", "product": parsed.model_dump(mode="json"),
            "facts": {k: f.model_dump() for k, f in facts.items()}, "fact_order": list(facts),
            "settings": parsed_settings.model_dump(mode="json"), "injection_log": removed,
            "sections": {}, "progress": [], "usage": [], "review": None, "error": None}
        self.store.save(doc)
        return doc

    def _config(self, product_id: str) -> dict:
        return {"configurable": {"thread_id": product_id}, "recursion_limit": 200}

    def generate(self, product_id: str) -> None:
        doc = self.store.get(product_id)
        self._run(product_id, initial_state(load_facts(doc), doc["product"].get("notes"), doc["settings"]["tone"],
                                            doc["settings"]["temperature"]))

    def resume_unfinished(self) -> None:
        """After a restart, continue interrupted products from their last checkpoint."""
        for doc in self.store.list("generating"):
            snapshot = self.graph.get_state(self._config(doc["id"]))
            if snapshot.interrupts:  # stopped just before the review decision was used
                self.store.update(doc["id"], status="needs_review", review=snapshot.interrupts[0].value)
            elif snapshot.values:
                self._run(doc["id"], None)
            else:
                self.generate(doc["id"])

    def retry(self, product_id: str) -> None:
        """Continue a failed product from its last good step."""
        if self.graph.get_state(self._config(product_id)).values:
            self._run(product_id, None)
        else:
            self.generate(product_id)

    def resume_review(self, product_id: str, decision: str) -> None:
        if self.graph.get_state(self._config(product_id)).interrupts:
            self._run(product_id, Command(resume=decision))
        else:  # the checkpoint was lost, for example after moving servers
            status = "published" if decision == "approve" else "rejected"
            self.store.update(product_id, status=status, review=None)

    def _run(self, product_id: str, graph_input) -> None:
        config = self._config(product_id)
        try:
            # Save after every step, so the admin can watch progress.
            for state in self.graph.stream(graph_input, config, stream_mode="values"):
                self.store.update(product_id, progress=state.get("log", []), sections=state.get("sections", {}),
                                  usage=state.get("usage", []))
            snapshot = self.graph.get_state(config)
            if snapshot.interrupts:
                self.store.update(product_id, status="needs_review", review=snapshot.interrupts[0].value)
            else:
                self.store.update(product_id, status=snapshot.values["status"], review=None)
        except Exception as exc:
            log.exception("Generation failed for %s", product_id)
            self.store.update(product_id, status="failed", error=f"{type(exc).__name__}: {exc}"[:300])


def _rows(facts: list[Fact]) -> dict[str, list[str]]:
    """Values by label. The items of one list share a label, so they also share a row."""
    rows: dict[str, list[str]] = {}
    for f in facts:
        rows.setdefault(f.label, []).append(f.value)
    return rows


def product_page(doc: dict) -> dict:
    """What a shopper is allowed to see."""
    facts = load_facts(doc)
    return {"id": doc["id"], "category": doc["product"]["category"], "name": facts["name"].value,
            "brand": facts["brand"].value, "cost": facts["cost"].value,
            "content": rendered_content(doc["sections"], facts),
            "specs": [{"label": label, "value": ", ".join(values)} for label, values in
                      _rows([f for f in facts.values() if f.field not in ("name", "brand", "cost")]).items()]}


def product_card(doc: dict) -> dict:
    """The listing card: the page's title, price and its first few key specs."""
    page = product_page(doc)
    facts = load_facts(doc)
    key_specs = [{"label": label, "value": values[0]} for label, values in
                 _rows([f for f in facts.values() if f.kind == "must" and f.field not in ("name", "brand", "color")]).items()]
    return {**{k: page[k] for k in ("id", "name", "brand", "category", "cost")},
            "title": page["content"]["title"], "specs": key_specs[:4]}
