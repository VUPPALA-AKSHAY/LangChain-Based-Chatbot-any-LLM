"""Calls Cloudflare Workers AI and translates its errors."""
import os
import re

import httpx

from .settings import MODEL


class ChatError(Exception):
    def __init__(self, message, status=502):
        super().__init__(message)
        self.status = status


def generate(value):
    account = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
    token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
    if not token or not re.fullmatch(r"[a-fA-F0-9]{32}", account):
        raise ChatError("Set the Cloudflare account ID and API token in the server environment.", 503)

    roles = {"human": "user", "ai": "assistant", "system": "system"}
    messages = [{"role": roles[m.type], "content": m.content} for m in value.to_messages()]
    try:
        response = httpx.post(
            f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1/chat/completions",
            headers={"Authorization": f"Bearer {token}"},
            json={"model": MODEL, "messages": messages, "max_tokens": 384}, timeout=60,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        hints = {401: "Check the server token.", 403: "Check Workers AI permissions.",
                 429: "Wait before retrying."}
        raise ChatError(f"Cloudflare returned HTTP {status}. " + hints.get(status, "Check model availability."),
                        429 if status == 429 else 502) from exc
    except httpx.RequestError as exc:
        raise ChatError("Workers AI could not be reached. Please retry.", 503) from exc

    try:
        answer = response.json()["choices"][0]["message"]["content"]
    except (ValueError, IndexError, TypeError, KeyError) as exc:
        raise ChatError("Unexpected response from Workers AI.") from exc
    if not isinstance(answer, str) or not answer.strip():
        raise ChatError("Workers AI returned an empty reply.")
    return answer.strip()
