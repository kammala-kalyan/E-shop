"""Steps 1-3: filter the admin's JSON, validate it, and report fixable errors."""
from pydantic import ValidationError

from .injection import filter_product
from .schemas import ProductBase, Settings, product_adapter


class IntakeError(Exception):
    def __init__(self, errors: list[dict], removed: list[dict]):
        super().__init__("Invalid product data")
        self.errors, self.removed = errors, removed


def _errors(exc: ValidationError, skip_tag: bool) -> list[dict]:
    out = []
    for e in exc.errors():
        loc = [str(p) for p in e["loc"]]
        # For products the first location part is the category name, not a field.
        if skip_tag and len(loc) > 1:
            loc = loc[1:]
        out.append({"field": ".".join(loc) or "category", "message": e["msg"]})
    return out


def validate_input(product: dict, settings: dict | None = None) -> tuple[ProductBase, Settings, list[dict]]:
    safe, removed = filter_product(product)
    errors, parsed, parsed_settings = [], None, None
    try:
        parsed = product_adapter.validate_python(safe)
    except ValidationError as exc:
        errors += _errors(exc, skip_tag=True)
    try:
        parsed_settings = Settings.model_validate(settings or {})
    except ValidationError as exc:
        errors += _errors(exc, skip_tag=False)
    if errors:
        raise IntakeError(errors, removed)
    return parsed, parsed_settings, removed
