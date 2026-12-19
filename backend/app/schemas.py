"""Product input models. Each category has its own typed spec fields.

Every field has a kind:
  must     - has to appear in the generated text (title, bullets or body)
  table    - shown in the specs table only
  internal - never shown and never sent to the LLM
"""
from enum import Enum
from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter


class Tone(str, Enum):
    professional = "professional"
    friendly = "friendly"
    premium = "premium"


def spec(kind: str, unit: str = "", optional: bool = True, **rules):
    default = None if optional else ...
    return Field(default, json_schema_extra={"kind": kind, "unit": unit}, **rules)


class ProductBase(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = spec("must", optional=False, min_length=2, max_length=80)
    brand: str = spec("must", optional=False, min_length=1, max_length=40)
    cost: float = spec("table", "INR", optional=False, gt=0, le=10_000_000)
    color: str | None = spec("must", max_length=40)
    warranty: int | None = spec("table", "years", ge=0, le=25)
    certifications: str | None = spec("table", max_length=100)
    sku: str | None = spec("internal", max_length=40)
    # Merchant notes only help the planner choose what to lead with.
    # They are never evidence for a claim.
    notes: str | None = spec("internal", max_length=1000)


class Smartphone(ProductBase):
    category: Literal["smartphone"]
    battery_capacity: int = spec("must", "mAh", optional=False, ge=500, le=30000)
    ram: int = spec("must", "GB", optional=False, ge=1, le=64)
    storage: int = spec("must", "GB", optional=False, ge=8, le=4096)
    display_size: float | None = spec("must", "inch", ge=3, le=10)
    display_type: str | None = spec("must", max_length=40)
    refresh_rate: int | None = spec("must", "Hz", ge=30, le=240)
    processor: str | None = spec("must", max_length=60)
    main_camera: int | None = spec("must", "MP", ge=1, le=300)
    fast_charging: int | None = spec("must", "W", ge=5, le=300)
    wireless_charging: bool | None = spec("must")
    water_resistance: str | None = spec("must", max_length=40)
    weight: float | None = spec("table", "g", gt=0, le=1000)
    model_number: str | None = spec("table", max_length=40)


class WashingMachine(ProductBase):
    category: Literal["washing_machine"]
    capacity: float = spec("must", "kg", optional=False, ge=1, le=30)
    load_type: Literal["front load", "top load"] = spec("must", optional=False)
    spin_speed: int | None = spec("must", "RPM", ge=100, le=3000)
    wash_programs: int | None = spec("must", "", ge=1, le=100)
    energy_rating: str | None = spec("must", max_length=40)
    inverter_motor: bool | None = spec("must")
    child_lock: bool | None = spec("must")
    noise_level: int | None = spec("table", "dB", ge=10, le=120)
    weight: float | None = spec("table", "kg", gt=0, le=200)
    dimensions: str | None = spec("table", max_length=60)
    model_number: str | None = spec("table", max_length=40)


Product = Annotated[Union[Smartphone, WashingMachine], Field(discriminator="category")]
product_adapter = TypeAdapter(Product)


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tone: Tone = Tone.professional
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
    if unit == "years" and value == 1:
        unit = "year"
    return f"{value} {unit}".strip()


def _label(name: str) -> str:
    return {"ram": "RAM", "sku": "SKU"}.get(name, name.replace("_", " ").capitalize())


def build_facts(product: ProductBase) -> dict[str, Fact]:
    """Customer-facing facts only. Empty and internal fields are left out."""
    category = product.category.replace("_", " ")
    facts = {"category": Fact(field="category", label="Category", value=category, kind="table", is_flag=False)}
    for name, info in type(product).model_fields.items():
        extra = info.json_schema_extra or {}
        value = getattr(product, name)
        if value is None or extra.get("kind", "internal") == "internal":
            continue
        # "wireless charging: No" belongs in the table, not in the sales text.
        kind = "table" if value is False else extra["kind"]
        facts[name] = Fact(
            field=name,
            label=_label(name),
            value=_display(value, extra["unit"]),
            kind=kind,
            is_flag=isinstance(value, bool),
        )
    return facts


def load_facts(stored: dict[str, dict]) -> dict[str, Fact]:
    """Read saved facts back in schema order, because Firestore doesn't keep map order."""
    order = ["category", *Smartphone.model_fields, *WashingMachine.model_fields]
    return {k: Fact(**stored[k]) for k in sorted(stored, key=order.index)}


def form_schema() -> list[dict]:
    """Field descriptions for the admin form, one entry per category."""
    out = []
    for model in (Smartphone, WashingMachine):
        js = model.model_json_schema()
        fields = []
        for name, p in js["properties"].items():
            if name == "category":
                continue
            # Optional fields are "type or null": take the real type.
            real = next((o for o in p.get("anyOf", []) if o.get("type") != "null"), p)
            fields.append({"name": name, "label": _label(name), "kind": p["kind"],
                           "unit": p["unit"], "type": real["type"], "required": name in js["required"],
                           "options": real.get("enum"), "max_length": real.get("maxLength")})
        category = js["properties"]["category"]["const"]
        out.append({"category": category, "label": category.replace("_", " ").capitalize(), "fields": fields})
    return out
