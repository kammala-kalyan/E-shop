"""Code checks (step 8). No LLM here: every rule gives the same answer every time."""
import re

from .schemas import Fact

PLACEHOLDER = re.compile(r"\{\{\s*product\.([a-z_]+)\s*\}\}")

# section -> {part: (min count, max count, max characters after filling)}
FORMAT = {
    "seo": {"meta_title": (1, 1, 70), "meta_description": (1, 1, 170), "keyword": (3, 8, 50)},
    "title": {"title": (1, 1, 150)},
    "bullets": {"bullet": (1, 5, 220)},
    "body": {"sentence": (1, 8, 320)},
}
VISIBLE = ["title", "bullets", "body"]

# Risky wording -> fields that can prove it. No fields means it is always rejected.
RISKY = [(re.compile(p, re.I), fields) for p, fields in [
    (r"\bwater[\s-]?(proof|resistant|resistance)\b|\bsplash[\s-]?(proof|resistant)\b", ["water_resistance"]),
    (r"\b(fast|quick|rapid|turbo)[\s-]?charg\w*", ["fast_charging"]),
    (r"\bwireless(ly)?\b", ["wireless_charging"]),
    (r"\b(energy|power)[\s-]?(efficient|efficiency|saving)\b|\bsaves? (energy|power|electricity)\b", ["energy_rating"]),
    (r"\b(silent|quiet|noiseless|whisper)\w*", ["noise_level"]),
    (r"\b(certified|approved|lab[\s-]tested)\b", ["certifications"]),
    (r"\b(durable|durability|rugged|shock[\s-]?proof|scratch[\s-]?(proof|resistant)|unbreakable)\b", []),
    (r"\b(long[\s-]?lasting|all[\s-]?day|day[\s-]long)\b", []),
    (r"\b(eco[\s-]?friendly|sustainable|organic|non[\s-]?toxic)\b", []),
    (r"\b(best|no\.? ?1|number one|guaranteed?|perfect|ultimate|unbeatable|flawless|"
     r"world[\s-]class|cheapest|unmatched|revolutionary)\b", []),
]]


NUMBER_WORDS = re.compile(
    r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\w+teen|(twen|thir|for|fif|six|seven|eigh|nine)ty|"
    r"hundred|thousand|lakh|million)\b", re.I)
# Values read with a vowel sound: "an 8 GB", "an AMOLED", "an LCD".
VOWEL_SOUND = re.compile(r"(8|1[18](?!\d)|[aeio]|[FHLMNRSX][A-Z]{1,3}\b)")


def mistake(kind: str, text: str, reason: str) -> dict:
    return {"kind": kind, "text": text, "reason": reason}


def render(text: str, facts: dict[str, Fact]) -> str:
    """Fill placeholders with the real values."""
    def article(m):
        if m[2] not in facts:
            return m[0]
        value = facts[m[2]].value
        vowel = VOWEL_SOUND.match(value) or VOWEL_SOUND.match(value[0].lower())
        return m[1][0] + ("n " if vowel else " ") + m[0][len(m[1]) + 1:]
    text = re.sub(r"\b([Aa]n?) " + PLACEHOLDER.pattern, article, text)
    return PLACEHOLDER.sub(lambda m: facts[m[1]].value if m[1] in facts else m[0], text)


def used_fields(items: list[dict], facts: dict[str, Fact]) -> set[str]:
    """Valued fields count only through a placeholder. Yes/no fields have no
    value to insert, so look for the first word of their name in the text:
    "wireless", "inverter", "child". The judge then checks the claim itself."""
    used = set()
    for item in items:
        used |= {f for f in PLACEHOLDER.findall(item["text"]) if f in facts}
        used |= {f for f, x in facts.items() if x.is_flag and f.split("_")[0] in item["text"].lower()}
    return used


def check_section(section: str, items: list[dict], facts: dict[str, Fact]) -> list[dict]:
    found = []
    for part, (low, high, _) in FORMAT[section].items():
        count = sum(i["part"] == part for i in items)
        if not low <= count <= high:
            found.append(mistake("format", "", f"Expected {low} to {high} of '{part}', got {count}."))

    for item in items:
        text = item["text"]
        for field in PLACEHOLDER.findall(text):
            if field not in facts:
                found.append(mistake("placeholder", text, f"product.{field} does not exist in the data."))
            elif facts[field].is_flag:
                found.append(mistake("placeholder", text,
                                     f"product.{field} is a yes/no field. Describe it in words."))
        bare = PLACEHOLDER.sub(" ", text)
        if "{{" in bare or "}}" in bare:
            found.append(mistake("placeholder", text, "Malformed placeholder. Use {{product.field_name}}."))
        if re.search(r"\d", bare) or NUMBER_WORDS.search(bare):
            found.append(mistake("typed_number", text, "A number was typed. Use a placeholder instead."))
        for pattern, proof in RISKY:
            hit = pattern.search(bare)
            if hit and not any(f in facts and facts[f].value != "No" for f in proof):
                found.append(mistake("risky_word", text, f"'{hit[0]}' is not backed by the product data."))
        limit = FORMAT[section].get(item["part"], (0, 0, 0))[2]
        length = len(render(text, facts))
        if not text.strip() or (limit and length > limit):
            found.append(mistake("format", text, f"Must be 1 to {limit} characters, got {length}."))
    return found


def missing_fields(sections: dict[str, dict], facts: dict[str, Fact]) -> list[str]:
    """JSON -> content: must-mention fields that no visible section uses."""
    used = set()
    for name in VISIBLE:
        used |= used_fields(sections.get(name, {}).get("items", []), facts)
    return [f for f, fact in facts.items() if fact.kind == "must" and f not in used]
