"""Gemini client: structured JSON output, retries, and fallback models."""
import re
import time
from typing import Protocol, TypeVar

import httpx
import httpx2  # used by google-genai 3.x
from pydantic import BaseModel

from . import config

T = TypeVar("T", bound=BaseModel)
RETRYABLE = {429, 500, 502, 503, 504}


class LLMError(Exception):
    pass


class LLM(Protocol):
    def generate(self, role: str, system: str, prompt: str, schema: type[T], temperature: float) -> tuple[T, dict]: ...


class GeminiLLM:
    def __init__(self, rounds: int = 4, judge_models: list[str] | None = None,
                 timeout: int = config.LLM_TIMEOUT_SECONDS):
        from google import genai
        if not config.GEMINI_API_KEY:
            raise LLMError("GEMINI_API_KEY is missing. Add it to backend/.env")
        self.client = genai.Client(api_key=config.GEMINI_API_KEY,
                                   http_options={"timeout": timeout * 1000})
        self.rounds = rounds
        self.judge_models = judge_models or config.JUDGE_MODELS

    def generate(self, role, system, prompt, schema, temperature):
        from google.genai import errors, types
        models = self.judge_models if role == "judge" else config.WRITER_MODELS
        last = "no models configured"
        # Try every model once, then wait and go round again. These retries are
        # for API problems only and never use up a section's rewrites.
        for attempt in range(self.rounds):
            wait = 2.0 ** (attempt + 1)
            for model in models:
                start = time.time()
                try:
                    r = self.client.models.generate_content(
                        model=model, contents=prompt,
                        config=types.GenerateContentConfig(
                            system_instruction=system, temperature=temperature,
                            response_mime_type="application/json", response_schema=schema))
                    if r.parsed is None:
                        last = f"{model}: empty or invalid JSON"
                        continue
                    meta = r.usage_metadata
                    return r.parsed, {
                        "role": role, "model": model, "seconds": round(time.time() - start, 2),
                        "input_tokens": meta.prompt_token_count or 0,
                        "output_tokens": (meta.candidates_token_count or 0) + (meta.thoughts_token_count or 0)}
                except (httpx.TransportError, httpx2.TransportError) as exc:
                    last = f"{model}: {type(exc).__name__}"
                except errors.APIError as exc:
                    last = f"{model}: {exc.code} {exc.status}"
                    if exc.code == 404:
                        continue
                    if exc.code not in RETRYABLE:
                        raise LLMError(last) from exc
                    hint = re.search(r"retry in ([\d.]+)s", str(exc))
                    if hint:
                        wait = max(wait, min(float(hint[1]) + 1, 65))
            if attempt < self.rounds - 1:
                time.sleep(wait)
        raise LLMError(f"All models failed. Last error: {last}")
