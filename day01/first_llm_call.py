"""Day 1 - first production-style LLM call.

Not a hello-world: structured output validated by Pydantic, latency and token
accounting, and a provider fallback. Run from the course root:
    uv run python day01/first_llm_call.py
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# Both providers speak the OpenAI wire format, so one client class covers both.
# Model IDs change often: keep them in .env, never hard-code them in business logic.
PROVIDERS = [
    ("gemini", "GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/openai/",
     os.getenv("GEMINI_MODEL", "gemini-3.6-flash")),
    ("groq", "GROQ_API_KEY", "https://api.groq.com/openai/v1",
     os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")),
]


class TicketTriage(BaseModel):
    category: str = Field(description="one of: billing, delivery, account, other")
    urgency: int = Field(ge=1, le=5)
    needs_human: bool
    summary: str = Field(max_length=160)


TICKET = (
    "Hi, I paid Rs 1,499 twice for the same order #A-7731 on WhatsApp checkout. "
    "Refund one please, my rent is due tomorrow."
)

SYSTEM = (
    "You triage customer-support messages. Reply with ONLY a JSON object with keys "
    "category (billing|delivery|account|other), urgency (1-5), needs_human (bool), summary (<=160 chars)."
)


def triage(ticket: str) -> None:
    last_error = "no GEMINI_API_KEY or GROQ_API_KEY found in .env"
    for name, key_env, base_url, model in PROVIDERS:
        key = os.getenv(key_env)
        if not key:
            continue
        client = OpenAI(api_key=key, base_url=base_url, timeout=30, max_retries=2)
        start = time.perf_counter()
        try:
            resp = client.chat.completions.create(
                model=model,
                temperature=0,
                response_format={"type": "json_object"},
                messages=[{"role": "system", "content": SYSTEM},
                          {"role": "user", "content": ticket}],
            )
            ms = (time.perf_counter() - start) * 1000
            raw = resp.choices[0].message.content
            result = TicketTriage.model_validate(json.loads(raw))
            u = resp.usage
            print(f"provider={name} model={model} latency_ms={ms:.0f} "
                  f"tokens_in={u.prompt_tokens} tokens_out={u.completion_tokens}")
            print(result.model_dump_json(indent=2))
            return
        except (ValidationError, json.JSONDecodeError) as exc:
            last_error = f"{name}: invalid structured output: {exc}"
        except Exception as exc:  # network, auth, rate limit
            last_error = f"{name}: {type(exc).__name__}: {exc}"
        print(f"falling back after -> {last_error}")
    raise SystemExit(f"All providers failed. Last error: {last_error}")


if __name__ == "__main__":
    triage(TICKET)
