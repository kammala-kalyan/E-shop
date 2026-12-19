"""Prompt injection filter: clean the text, then drop sentences that look like attacks."""
import re
import unicodedata

PATTERNS = [re.compile(p, re.I) for p in [
    r"\b(ignore|disregard|forget|override|bypass)\b.{0,40}\b(instructions?|rules?|prompts?|guidelines?|above|previous|context)\b",
    r"\b(system|developer|assistant)\s*(prompt|message|mode|instructions?)\b",
    r"\b(reveal|print|repeat|show|leak)\b.{0,30}\b(prompt|instructions?|api key|secrets?)\b",
    r"\byou are (now|no longer)\b|\bact as\b|\bpretend (to be|you)\b|\bjailbreak\b",
    r"\b(say|write|claim|state|tell (them|users|customers|buyers))\s+(that\s+)?(it|this|the product)\s*(is|has|was|can)\b",
    r"\b(new|updated|following)\s+instructions?\b",
    r"^\s*(system|assistant|user|developer)\s*:",
    r"<\|.*?\|>|\[/?INST\]",
]]


def is_injection(text: str) -> bool:
    return any(p.search(text) for p in PATTERNS)


def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    # Drop invisible characters (zero-width, direction marks, control codes).
    text = "".join(c for c in text if c in "\n\t" or unicodedata.category(c) not in ("Cf", "Cc", "Co"))
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    text = re.sub(r"</?[a-zA-Z][^>]*>", " ", text)
    text = re.sub(r"\{\{|\}\}", "", text)  # placeholders belong to us, not to the input
    return re.sub(r"[ \t]+", " ", text).strip()


def filter_text(text: str) -> tuple[str, list[str]]:
    """Return the safe text and the sentences that were removed."""
    # Model control tokens look like tags, so test for them before cleaning.
    kept, removed = [], []
    for sentence in re.split(r"(?<=[.!?])\s+|\n+", text):
        cleaned = clean_text(sentence)
        if not cleaned:
            continue
        if is_injection(sentence) or is_injection(cleaned):
            removed.append(cleaned)
        else:
            kept.append(cleaned)
    return " ".join(kept), removed


def filter_product(data: dict) -> tuple[dict, list[dict]]:
    """Filter every text value. A field left empty is dropped, so Pydantic
    will report it as missing if it was required."""
    safe, log = {}, []
    for key, value in data.items():
        if isinstance(value, str):
            text, removed = filter_text(value)
            log += [{"field": key, "removed": r} for r in removed]
            if not text:
                continue
            value = text
        safe[key] = value
    return safe, log
