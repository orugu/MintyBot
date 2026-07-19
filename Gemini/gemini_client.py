"""Gemini API client with multi-key rotation.

GEMINI_API_KEYS in .env accepts multiple keys separated by comma and/or
whitespace, e.g.:
    GEMINI_API_KEYS=AIzaSy...key1, AIzaSy...key2
When a key hits a rate limit / quota error, the next key is tried
automatically before giving up.
"""

import itertools
import os
import re
from typing import Optional

from google import genai
from google.genai import errors, types

from src import settings

# Status codes worth rotating to the next key for, rather than failing immediately.
_ROTATE_ON_CODES = {429, 403}

_pool = None


def _parse_keys(raw: str) -> list[str]:
    if not raw:
        return []
    return [key for key in re.split(r"[,\s]+", raw) if key]


class _GeminiKeyPool:
    """Round-robins across configured API keys, caching one client per key."""

    def __init__(self, keys: list[str]):
        if not keys:
            raise ValueError(
                "Gemini API 키가 설정되지 않았습니다. .env의 GEMINI_API_KEYS를 확인하세요."
            )
        self._keys = keys
        self._clients = {key: genai.Client(api_key=key) for key in keys}
        self._cycle = itertools.cycle(keys)

    def __len__(self) -> int:
        return len(self._keys)

    def clients_in_rotation_order(self):
        """Yield each client exactly once, starting from the next key in line."""
        for _ in range(len(self._keys)):
            yield self._clients[next(self._cycle)]


def _get_pool() -> _GeminiKeyPool:
    global _pool
    if _pool is None:
        raw = os.getenv("GEMINI_API_KEYS") or os.getenv("GEMINI_API_KEY", "")
        _pool = _GeminiKeyPool(_parse_keys(raw))
    return _pool


async def generate(prompt: str, system_instruction: str) -> str:
    """Generate content, rotating to the next key on rate-limit/quota errors."""
    pool = _get_pool()
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    last_error: Optional[Exception] = None

    for client in pool.clients_in_rotation_order():
        try:
            response = await client.aio.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    max_output_tokens=1024,
                ),
            )
            return response.text or "(빈 응답이 반환되었습니다)"
        except errors.APIError as e:
            last_error = e
            if e.code in _ROTATE_ON_CODES and len(pool) > 1:
                settings.logger.warning(
                    f"[Gemini] key rotation triggered (code={e.code}): {e.message}"
                )
                continue
            raise

    raise last_error or RuntimeError("사용 가능한 Gemini API 키가 없습니다.")
