"""Optional wording only. No client identifiers or raw requests in the prompt."""
import json
import os
from concurrent.futures import Future, ThreadPoolExecutor
from urllib.request import Request, urlopen

from pydantic import BaseModel, ConfigDict, Field

POOL = ThreadPoolExecutor(max_workers=2)


class Wording(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    opening: str = Field(min_length=10, max_length=75, pattern=r"^Thanks [a-zA-Z ,'-]+\.$")


def available() -> bool:
    return bool(os.getenv("GROQ_API_KEY") or os.getenv("GEMINI_API_KEY"))


def _opening(kind: str) -> str:
    groq = os.getenv("GROQ_API_KEY")
    prompt = (f"Write a polite acknowledgement for an HR {kind} request. "
              'Return JSON only with one key "opening", one sentence starting with Thanks '
              "and ending in a period, under 75 characters. No commitments.")
    if groq:
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {"Authorization": f"Bearer {groq}"}
        payload = {"model": "openai/gpt-oss-120b", "response_format": {"type": "json_object"},
                   "messages": [{"role": "user", "content": prompt}]}
    else:
        url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        headers = {"x-goog-api-key": os.environ["GEMINI_API_KEY"]}
        payload = {"contents": [{"parts": [{"text": prompt}]}],
                   "generationConfig": {"responseMimeType": "application/json"}}
    request = Request(url, json.dumps(payload).encode(),
                  {**headers, "Content-Type": "application/json", "User-Agent": "client-brief-builder/1.0"})
    with urlopen(request, timeout=4) as response:
        data = json.load(response)
    raw = data["choices"][0]["message"]["content"] if groq else data["candidates"][0]["content"]["parts"][0]["text"]
    return Wording.model_validate_json(raw).opening


def suggest(kind: str) -> Future[str]:
    return POOL.submit(_opening, kind)
