"""Product input models. A product can belong to any category: a few fields are
common to every product, and everything else the merchant sends is a detail.

Every field has a kind:
  must     - has to appear in the generated text (title, bullets or body)
  table    - shown in the specs table only
  internal - never shown and never sent to the LLM
"""
import re
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

KEY_DETAILS = 12  # the first details are used in the text, later ones only in the specs table
LONG_VALUE = 80  # longer values don't fit in a sentence, so they stay in the specs table

# These two categories may leave units out, so {"ram": 8} is shown as "8 GB". In any other
# category the unit belongs in the value ("240 g"), because the shop never guesses one.
UNITS = {
    "smartphone": {"battery_capacity": "mAh", "ram": "GB", "storage": "GB", "display_size": "inch",
                   "refresh_rate": "Hz", "main_camera": "MP", "fast_charging": "W", "weight": "g"},
    "washing_machine": {"capacity": "kg", "spin_speed": "RPM", "noise_level": "dB", "weight": "kg"},
}
# Reference details and shop bookkeeping that don't belong in the sales text.
TABLE_ONLY = {"weight", "dimensions", "model_number", "noise_level", "mrp", "discount", "stock", "in_stock", "availability",
              "quantity", "rating", "reviews", "tags"}


def spec(kind: str, unit: str = "", optional: bool = True, **rules):
    default = None if optional else ...
    return Field(default, json_schema_extra={"kind": kind, "unit": unit}, **rules)


class Detail(BaseModel):
    """One attribute that isn't common to every product, such as the sole of a shoe."""
    label: str
    value: bool | int | float | str


class Product(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, coerce_numbers_to_str=True)

    category: str = spec("table", optional=False, min_length=2, max_length=60)
    name: str = spec("must", optional=False, min_length=2, max_length=80)
    brand: str = spec("must", optional=False, min_length=1, max_length=40)
    cost: float = spec("table", "INR", optional=False, gt=0, le=10_000_000)
    color: str | None = spec("must")
    warranty: str | Annotated[int, Field(strict=True, ge=0)] | None = spec("table", "years")
    certifications: str | None = spec("table")
    sku: str | None = spec("internal", max_length=40)
    # Merchant notes only help the planner choose what to lead with.
    # They are never evidence for a claim.
    notes: str | None = spec("internal", max_length=1000)
    details: dict[str, Detail] = {}


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    tone: str = Field("professional", min_length=2, max_length=100)  # any tone, in the admin's own words
    temperature: float = Field(0.5, ge=0, le=1)


class Fact(BaseModel):
    """One product attribute, ready to show or insert into text."""
    field: str
    label: str
    value: str
    kind: str
    is_flag: bool  # true/false attributes have no value to insert


def _display(value, unit: str) -> str:
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, float):
        value = f"{value:g}" if value < 1_000_000 else f"{value:.0f}"
    if not re.fullmatch(r"\d+(\.\d+)?", str(value)):
        unit = ""  # "6 months" already says what it means
    if unit == "years" and str(value) == "1":
        unit = "year"
    return f"{value} {unit}".strip()


def label_of(name: str) -> str:
    """Turn "battery_capacity" into "Battery capacity". Capitals the merchant typed are kept."""
    name = name.replace("_", " ")
    return {"ram": "RAM", "sku": "SKU"}.get(name.lower(), name[:1].upper() + name[1:])


def build_facts(product: Product) -> dict[str, Fact]:
    """Customer-facing facts only. Empty and internal fields are left out."""
    facts: dict[str, Fact] = {}

    def add(field: str, label: str, value, unit: str, kind: str):
        shown = _display(value, unit)
        # "wireless charging: No" belongs in the table, not in the sales text.
        if value is False or len(shown) > LONG_VALUE:
            kind = "table"
        facts[field] = Fact(field=field, label=label, value=shown, kind=kind, is_flag=isinstance(value, bool))
        return kind

    for name, info in Product.model_fields.items():
        extra, value = info.json_schema_extra or {}, getattr(product, name)
        if value is None or extra.get("kind", "internal") == "internal":
            continue
        add(name, label_of(name), value.replace("_", " ") if name == "category" else value, extra["unit"], extra["kind"])

    units = UNITS.get(product.category.lower().replace(" ", "_"), {})
    used = 0
    for name, detail in product.details.items():
        kind = "table" if name in TABLE_ONLY or used == KEY_DETAILS else "must"
        used += add(name, detail.label, detail.value, units.get(name, ""), kind) == "must"
    return facts


# Products saved before every category was allowed have no "fact_order". This is the order they used.
OLD_ORDER = """category name brand cost color warranty certifications battery_capacity ram storage display_size
display_type refresh_rate processor main_camera fast_charging wireless_charging water_resistance weight model_number
capacity load_type spin_speed wash_programs energy_rating inverter_motor child_lock noise_level dimensions""".split()


def load_facts(doc: dict) -> dict[str, Fact]:
    """Read a product's saved facts in their original order, because Firestore doesn't keep map order."""
    stored = doc["facts"]
    return {k: Fact(**stored[k]) for k in doc.get("fact_order") or OLD_ORDER if k in stored}


def form_schema() -> list[dict]:
    """The common fields, so the admin form builds itself."""
    js = Product.model_json_schema()
    out = []
    for name, p in js["properties"].items():
        if name == "details":
            continue
        # Optional fields are "type or null": take the real type.
        real = next((o for o in p.get("anyOf", []) if o.get("type") != "null"), p)
        out.append({"name": name, "label": label_of(name), "kind": p["kind"], "unit": p["unit"],
                    "type": real["type"], "required": name in js["required"], "max_length": real.get("maxLength")})
    return out
