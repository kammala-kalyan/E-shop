"""The LangGraph workflow.

planner -> prompt_builder -> writers -> code_checks -> llm_judge
   ^             ^                          |             |
   |             +------ mistake_report <---+-------------+
   +-- missing field --------+
When everything passes: publish. After 4 failed rewrites: human_review.
"""
from operator import add
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send, interrupt

from . import prompts
from .checks import VISIBLE, check_section, missing_fields, mistake, remove_doubled_words, render
from .config import MAX_REWRITES
from .llm import LLM
from .schemas import Fact

# Section states: todo -> draft -> code_ok -> verified, or exhausted after MAX_REWRITES.


def merge(old: dict, new: dict) -> dict:
    return {**old, **new}


class State(TypedDict, total=False):
    facts: dict[str, dict]
    notes: str | None
    tone: str
    temperature: float
    phase: str                                  # "seo" first, then "main"
    plan: dict
    prompts: dict[str, str]
    sections: Annotated[dict[str, dict], merge]
    mistakes: dict[str, list[dict]]             # found in the current round
    missing: list[str]
    status: str
    log: Annotated[list[str], add]
    usage: Annotated[list[dict], add]


def _facts(state: State) -> dict[str, Fact]:
    return {k: Fact(**v) for k, v in state["facts"].items()}


def _in_state(state: State, name: str) -> list[str]:
    return [s for s, e in state.get("sections", {}).items() if e["state"] == name]


def judge_items(llm: LLM, facts: dict[str, Fact], items: dict[str, str], tone: str = "") -> tuple[dict[str, list[dict]], dict]:
    """Content -> JSON: return the unproven claims of each item."""
    result, usage = llm.generate("judge", prompts.JUDGE_SYSTEM, prompts.judge_prompt(facts, items, tone),
                                 prompts.Judgement, 0.0)
    found: dict[str, list[dict]] = {}
    judged = set()
    for v in result.verdicts:
        item_id = v.item_id.strip("[] ")
        if item_id not in items:
            continue
        judged.add(item_id)
        label, reason = v.label, v.reason
        # Don't take "supported" on trust: the evidence must be a real field.
        if label == "supported" and not any(f.removeprefix("product.") in facts for f in v.evidence_fields):
            label, reason = "unsupported", "No valid product field was given as evidence."
        if label in ("contradicted", "unsupported"):
            found.setdefault(item_id, []).append(mistake(label, v.claim, reason))
    for item_id in items.keys() - judged:  # an unchecked item never passes
        found[item_id] = [mistake("unchecked", items[item_id], "The judge could not confirm this. Make it simpler.")]
    return found, usage


def build_graph(llm: LLM, checkpointer=None):

    # ---------- 5. Planner ----------
    def planner(state: State):
        facts = _facts(state)
        if state.get("missing"):
            return place_missing(state, facts)

        must = [f for f, x in facts.items() if x.kind == "must"]
        plan, usage = llm.generate("planner", prompts.PLANNER_SYSTEM,
                                   prompts.plan_prompt(facts, state.get("notes")), prompts.plan_schema(facts), 0.2)

        def valid(names):
            return [n for n in dict.fromkeys(names) if n in must]

        fields = {"seo": valid(["brand", "name", *plan.seo_fields]),
                  "title": valid(["brand", "name", *plan.title_fields])[:5],
                  "bullets": valid(plan.bullet_fields),
                  "body": valid(["name", *plan.body_fields])}
        # Anything the planner forgot goes to the body, so nothing is lost.
        planned = {*fields["title"], *fields["bullets"], *fields["body"]}
        fields["body"] += [f for f in must if f not in planned]
        features = [f for f in must if f not in ("name", "brand")]
        fields["bullets"] = fields["bullets"] or features or must

        # Few facts means shorter content, so the writers have nothing to pad.
        return {
            "plan": {"fields": fields,
                     "subject": prompts.subject_of(plan, facts),
                     "bullet_count": max(1, min(5, len(fields["bullets"]))),
                     "sentence_count": max(1, min(6, (len(fields["body"]) + 1) // 2))},
            "phase": "seo",
            "sections": {"seo": {"state": "todo", "rewrites": 0, "items": [], "history": []}},
            "log": [f"Planner assigned {len(must)} facts"], "usage": [usage]}

    def place_missing(state: State, facts):
        sections, missing = state["sections"], state["missing"]
        open_sections = [s for s in ("body", "bullets", "title") 
                         if sections[s]["state"] == "todo" or sections[s]["rewrites"] < MAX_REWRITES]
        if not open_sections:
            return {"log": [f"No rewrites left to add: {', '.join(missing)}"]}
        fix, usage = llm.generate("planner", prompts.PLANNER_SYSTEM,
                                  prompts.fix_prompt(missing, sections), prompts.PlanFix, 0.0)
        chosen = {p.field: p.section for p in fix.placements}
        fields = {k: list(v) for k, v in state["plan"]["fields"].items()}
        updates: dict[str, dict] = {}
        for field in missing:
            section = chosen.get(field)
            if section not in open_sections:
                section = open_sections[0]
            if field not in fields[section]:
                fields[section].append(field)
            if section not in updates:
                e = sections[section]
                # Already queued for a rewrite this round: don't count it twice.
                extra = 0 if e["state"] == "todo" else 1
                updates[section] = {**e, "state": "todo", "rewrites": e["rewrites"] + extra,
                                    "history": list(e["history"])}
            how = "Describe it in words." if facts[field].is_flag else f"Include it as {{{{product.{field}}}}}."
            updates[section]["history"].append(mistake("missing_field", "", f"The fact '{field}' is missing. {how}"))
        return {"plan": {**state["plan"], "fields": fields}, "sections": updates, "missing": [],
                "log": [f"Planner placed missing facts: {', '.join(missing)}"], "usage": [usage]}

    # ---------- 6. Prompt builder (code) ----------
    def prompt_builder(state: State):
        facts = _facts(state)
        seo = state["sections"].get("seo", {})
        # Keywords are shared only after the SEO section has passed every check.
        keywords = ([i["text"] for i in seo["items"] if i["part"] == "keyword"]
                    if seo.get("state") == "verified" else [])
        return {"prompts": {s: prompts.build_prompt(s, facts, state["plan"], state["tone"], keywords, state["sections"][s])
                            for s in _in_state(state, "todo")}}

    def to_writers(state: State):
        return [Send(f"{s}_writer", {"section": s, "prompt": p, "entry": state["sections"][s],
                                     "temperature": state["temperature"]})
                for s, p in state["prompts"].items()]

    # ---------- 7. Writer agents ----------
    def writer(task: dict):
        section, entry = task["section"], task["entry"]
        temperature = prompts.temperature_for(section, task["temperature"], entry["rewrites"] > 0)
        draft, usage = llm.generate(f"{section}_writer", prompts.WRITER_SYSTEM, task["prompt"],
                                    prompts.SectionDraft, temperature)
        items = [i.model_dump() for i in draft.items]
        return {"sections": {section: {**entry, "items": items, "state": "draft"}},
                "log": [f"{section} writer finished (rewrite {entry['rewrites']})"
                        if entry["rewrites"] else f"{section} writer finished"],
                "usage": [usage]}

    # ---------- 8. Code checks ----------
    def code_checks(state: State):
        facts, found, updates = _facts(state), {}, {}
        for s in _in_state(state, "draft"):
            items = [{**i, "text": remove_doubled_words(i["text"], facts)} for i in state["sections"][s]["items"]]
            errors = check_section(s, items, facts)
            if errors:
                found[s] = errors
            updates[s] = {**state["sections"][s], "items": items, "state": "draft" if errors else "code_ok"}
        missing = missing_fields(state["sections"], facts) if state["phase"] == "main" else []
        count = sum(map(len, found.values()))
        return {"sections": updates, "mistakes": found, "missing": missing,
                "log": [f"Code checks: {count} mistakes, {len(missing)} missing facts"]}

    def after_checks(state: State):
        if state["mistakes"] or state["missing"]:
            return "mistake_report"
        return "llm_judge"

    # ---------- 9-10. LLM judge ----------
    def llm_judge(state: State):
        facts = _facts(state)
        todo = _in_state(state, "code_ok")
        items = {f"{s}-{n}": i["text"] for s in todo for n, i in enumerate(state["sections"][s]["items"])}
        by_item, usage = judge_items(llm, facts, items, state["tone"])
        found: dict[str, list[dict]] = {}
        for item_id, errors in by_item.items():
            found.setdefault(item_id.rsplit("-", 1)[0], []).extend(errors)
        return {"sections": {s: {**state["sections"][s], "state": "verified"} for s in todo if s not in found},
                "mistakes": found,
                "log": [f"Judge: {sum(map(len, found.values()))} unproven claims in {', '.join(todo)}"],
                "usage": [usage]}

    def after_judge(state: State):
        return "mistake_report" if state["mistakes"] else "next_step"

    # ---------- 11. Mistake report ----------
    def mistake_report(state: State):
        updates = {}
        for s, errors in state["mistakes"].items():
            e = state["sections"][s]
            history = e["history"] + [m for m in errors if m not in e["history"]]
            if e["rewrites"] >= MAX_REWRITES:
                updates[s] = {**e, "state": "exhausted", "history": history, "open": errors}
            else:
                updates[s] = {**e, "state": "todo", "rewrites": e["rewrites"] + 1, "history": history}
        return {"sections": updates, "mistakes": {}}

    def after_report(state: State):
        if state.get("missing") and state["phase"] == "main":
            return "planner"
        return continue_work(state)

    def after_planner(state: State):
        return "prompt_builder" if not state.get("missing") else continue_work(state)

    def continue_work(state: State):
        if _in_state(state, "todo"):
            return "prompt_builder"
        if _in_state(state, "code_ok"):
            return "llm_judge"
        return "next_step"

    # ---------- Move from SEO to the main sections, then finish ----------
    def next_step(state: State):
        if state["phase"] == "seo":
            return {"phase": "main", "sections": {
                s: {"state": "todo", "rewrites": 0, "items": [], "history": []} for s in VISIBLE}}
        return {"missing": missing_fields(state["sections"], _facts(state))}

    def after_step(state: State):
        if _in_state(state, "todo"):
            return "prompt_builder"
        if _in_state(state, "exhausted") or state.get("missing"):
            return "human_review"
        return "publish"

    # ---------- 12-13. Finish ----------
    def publish(state: State):
        return {"status": "published", "log": ["Published"]}

    def human_review(state: State):
        decision = interrupt({
            "mistakes": {s: state["sections"][s].get("open", []) for s in _in_state(state, "exhausted")},
            "missing": state.get("missing", [])})
        if decision == "approve":
            return {"log": ["Approved by a human"]}
        return {"status": "rejected", "log": ["Rejected by a human"]}

    def after_review(state: State):
        return END if state.get("status") == "rejected" else "publish"

    g = StateGraph(State)
    g.add_node("planner", planner)
    g.add_node("prompt_builder", prompt_builder)
    writers = [f"{s}_writer" for s in ("seo", *VISIBLE)]
    for w in writers:
        g.add_node(w, writer)
        g.add_edge(w, "code_checks")
    g.add_node("code_checks", code_checks)
    g.add_node("llm_judge", llm_judge)
    g.add_node("mistake_report", mistake_report)
    g.add_node("next_step", next_step)
    g.add_node("publish", publish)
    g.add_node("human_review", human_review)

    g.add_edge(START, "planner")
    g.add_conditional_edges("planner", after_planner, ["prompt_builder", "llm_judge", "next_step"])
    g.add_conditional_edges("prompt_builder", to_writers, writers)
    g.add_conditional_edges("code_checks", after_checks, ["mistake_report", "llm_judge"])
    g.add_conditional_edges("llm_judge", after_judge, ["mistake_report", "next_step"])
    g.add_conditional_edges("mistake_report", after_report, ["planner", "prompt_builder", "llm_judge", "next_step"])
    g.add_conditional_edges("next_step", after_step, ["prompt_builder", "human_review", "publish"])
    g.add_conditional_edges("human_review", after_review, ["publish", END])
    g.add_edge("publish", END)
    return g.compile(checkpointer=checkpointer)


def initial_state(facts: dict[str, Fact], notes: str | None, tone: str, temperature: float) -> State:
    return {"facts": {k: v.model_dump() for k, v in facts.items()}, "notes": notes,
            "tone": tone, "temperature": temperature, "sections": {}, "mistakes": {},
            "missing": [], "status": "generating", "log": [], "usage": []}


def rendered_content(sections: dict[str, dict], facts: dict[str, Fact]) -> dict:
    """Fill in the real values for display."""
    def texts(section, part):
        return [render(i["text"], facts) for i in sections.get(section, {}).get("items", []) if i["part"] == part]

    return {"title": " ".join(texts("title", "title")), "bullets": texts("bullets", "bullet"),
            "description": " ".join(texts("body", "sentence")),
            "seo": {"title": " ".join(texts("seo", "meta_title")),
                    "description": " ".join(texts("seo", "meta_description")),
                    "keywords": texts("seo", "keyword")}}
