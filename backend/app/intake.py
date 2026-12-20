"""Steps 1-3: read the admin's JSON, filter it, validate it, and report fixable errors.

The JSON can have any shape. Common fields are found under their usual names and everything
else becomes a product detail, so a new category needs no code change."""
import re
import unicodedata

from pydantic import ValidationError

from .injection import filter_fields, filter_text
from .schemas import LONG_VALUE, Product, Settings, label_of

COMMON = set(Product.model_fields) - {"details"}
# Other names merchants use for the common fields.
ALIASES = {"product_name": "name", "title": "name", "price": "cost", "product_id": "sku", "id": "sku",
           "colour": "color", "certification": "certifications"}
# These only group other fields, so their own name says nothing about the product.
GROUPS = {"specifications", "specs", "attributes", "details"}
# Marketing text. It can hint at what to lead with, but it proves nothing.
HINTS = {"notes", "description", "product_description", "short_description", "long_description", "summary", "overview", "tagline"}
YES_NO = {"yes": True, "true": True, "no": False, "false": False}
MAX_DETAILS, MAX_NAME, MAX_VALUE, MAX_NOTES = 60, 60, 300, 1000


class IntakeError(Exception):
    def __init__(self, errors: list[dict], removed: list[dict]):
        super().__init__("Invalid product data")
        self.errors, self.removed = errors, removed


def _words(key: str) -> str:
    """Split "battery_capacity" and "batteryCapacity" into words. "USB-C ports" stays as it is."""
    if re.fullmatch(r"[a-z]+([A-Z][a-z0-9]+)+", key):
        key = re.sub(r"(?=[A-Z])", " ", key).lower()
    return key.replace("_", " ").strip()


def _id(name: str) -> str:
    """The name used in placeholders: "USB-C ports" becomes "usb_c_ports"."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", plain.lower()).strip("_")


def _joined(values: list) -> str:
    return ", ".join(map(str, values))


def _flatten(data: dict, parent: str = "") -> list[tuple[str, object]]:
    """Bring nested objects and lists to the top, so that every value has one name.
    Only a short list of plain values, such as sizes, stays a list."""
    out = []
    for key, value in data.items():
        name = f"{parent} {_words(str(key))}".strip()
        inner = "" if _id(name) in GROUPS else name
        if isinstance(value, list):
            value = [v for v in value if v is not None]
            if any(isinstance(v, (dict, list)) for v in value) or len(_joined(value)) > LONG_VALUE:
                # One detail per item: "features #1", "features #2".
                value, inner = {f"#{n}": v for n, v in enumerate(value, 1)}, name
        if isinstance(value, dict):
            out += _flatten(value, inner)
        elif value is not None:
            out.append((name, value))
    return out


def _arrange(fields: list[tuple[str, object]]) -> tuple[dict, dict, list[dict]]:
    """Sort the values into common fields and details. Also return the admin's own name for each
    common field, so that an error about "price" doesn't talk about "cost"."""
    data, details, own_name, errors, notes = {}, {}, {}, [], []
    given = {_id(name) for name, _ in fields}

    def error(name, message):
        errors.append({"field": name, "message": message})

    def differs(a, b):
        return str(a).lower() != str(b).lower()  # 3499 and "3499" are the same

    for name, value in fields:
        value = _joined(value) if isinstance(value, list) else value
        key = _id(name)
        target = ALIASES.get(key, key)
        if target != key and target in ("name", "sku") and (target in given or target in data):
            if target == "name":
                notes.append(str(value))  # an extra title is only a hint, and an extra id is never shown
            continue
        key = target
        if key == "currency":
            if str(value).upper() not in ("INR", "RS", "₹"):
                error(name, "The shop sells in INR only. Convert the price first.")
            continue
        if key in HINTS:
            notes.append(str(value))
            continue
        if str(value).startswith(("http://", "https://")):
            continue  # links, such as images, are nothing to write about
        if len(name) > MAX_NAME or len(str(value)) > MAX_VALUE:
            error(name[:MAX_NAME], f"Too long. Names can have {MAX_NAME} characters and values {MAX_VALUE}.")
            continue

        if key in COMMON:
            own_name.setdefault(key, name)
            if differs(data.setdefault(key, value), value):
                error(name, "Given twice with different values.")
            continue
        if str(value).lower() in YES_NO:
            value = YES_NO[str(value).lower()]
            short = re.sub(r"^(is|has|supports)\s+", "", name, flags=re.I)  # "has bluetooth: yes"
            if _id(short) not in COMMON:
                name, key = short, _id(short)
        label = label_of(re.sub(r" #\d+$", "", name))  # the items of one list share its name
        if not key:
            error(name, "Use English letters in field names.")
        elif differs(details.setdefault(key, {"label": label, "value": value})["value"], value):
            error(name, "Given twice with different values.")

    if len(details) > MAX_DETAILS:
        error("details", f"There are {len(details)} details. The limit is {MAX_DETAILS}.")
    if notes:
        data["notes"] = " ".join(notes)[:MAX_NOTES]
    name, brand = str(data.get("name", "")), str(data.get("brand", ""))
    rest = name[len(brand):].strip()
    if brand and len(rest) > 1 and name.lower().startswith(brand.lower() + " "):
        data["name"] = rest  # the title already starts with the brand
    return {**data, "details": details}, own_name, errors


def validate_input(product: dict, settings: dict | None = None) -> tuple[Product, Settings, list[dict]]:
    fields, removed = filter_fields(_flatten(product))
    data, own_name, errors = _arrange(fields)
    settings = dict(settings or {})
    if isinstance(settings.get("tone"), str):  # free text, so it goes through the same filter
        settings["tone"], cut = filter_text(settings["tone"])
        removed += [{"field": "tone", "removed": r} for r in cut]
        if not settings["tone"]:
            del settings["tone"]

    parsed, parsed_settings = None, None
    try:
        parsed = Product.model_validate(data)
    except ValidationError as exc:
        errors += [{"field": own_name.get(e["loc"][0], str(e["loc"][0])), "message": e["msg"]} for e in exc.errors()]
    try:
        parsed_settings = Settings.model_validate(settings)
    except ValidationError as exc:
        errors += [{"field": str(e["loc"][0]), "message": e["msg"]} for e in exc.errors()]
    if errors:
        raise IntakeError(errors, removed)
    return parsed, parsed_settings, removed
