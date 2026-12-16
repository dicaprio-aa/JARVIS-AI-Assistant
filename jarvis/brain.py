"""Local Ollama chat and a few deterministic, device-local answers."""

from __future__ import annotations

import datetime as dt
import json
import re
import socket
from urllib import error, request

MODEL = "llama3.2:3b"
BASE_URL = "http://127.0.0.1:11434"
SYSTEM_PROMPT = (
    "You are J.A.R.V.I.S, a friendly and helpful personal AI assistant. "
    "Be clear and concise. You run locally without live internet access. "
    "Do not claim to have searched the internet, controlled the computer, "
    "set reminders, or performed an action unless it was actually done. "
    "When you do not know something, say so."
)


class BrainError(Exception):
    """An error with a message intended to help a user fix the problem."""


def _opener():
    # Requests are exclusively to loopback, even when Windows uses a proxy.
    return request.build_opener(request.ProxyHandler({}))


def status() -> str:
    """Return a concise status for the local Ollama service and model."""
    try:
        with _opener().open(f"{BASE_URL}/api/tags", timeout=3) as response:
            data = json.load(response)
        names = [entry.get("name", "") for entry in data.get("models", [])]
        if MODEL in names:
            return "AI READY"
        return "MODEL NOT DOWNLOADED"
    except (OSError, ValueError, error.URLError):
        return "OLLAMA OFFLINE"


def local_answer(message: str, now: dt.datetime | None = None) -> str | None:
    """Answer exact time/date requests using the computer's clock."""
    text = message.strip().lower().replace("’", "'")
    text = re.sub(r"^\s*(?:hey\s+)?jarvis[,\s]+", "", text)
    text = re.sub(r"[.!?]+$", "", text).strip()
    current = now or dt.datetime.now()
    if text in {"time", "what time is it", "what's the time", "what is the time", "tell me the time"}:
        return f"It is {current.strftime('%I:%M %p').lstrip('0')}."
    if text in {"date", "what is today's date", "what's today's date", "what is the date", "what's the date", "what date is it", "today's date"}:
        return f"Today is {current.strftime('%A, %d %B %Y')}."
    return None


def chat(history: list[dict[str, str]], user_message: str) -> str:
    """Generate a reply locally. History is kept in memory for this session."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(history[-12:])
    messages.append({"role": "user", "content": user_message})
    body = json.dumps({
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "options": {"num_ctx": 4096, "num_predict": 350},
    }).encode("utf-8")
    req = request.Request(
        f"{BASE_URL}/api/chat", data=body,
        headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        # The first answer can take longer while Ollama loads the model.
        with _opener().open(req, timeout=240) as response:
            result = json.load(response)
        answer = result.get("message", {}).get("content", "").strip()
        if not answer:
            raise BrainError("Ollama returned an empty reply. Please try again.")
        return answer
    except error.HTTPError as exc:
        if exc.code == 404:
            raise BrainError(
                "I can't find my AI model yet. Open a terminal and run: "
                "ollama pull llama3.2:3b"
            ) from exc
        raise BrainError(f"Ollama returned an error (HTTP {exc.code}). Please try again.") from exc
    except (TimeoutError, socket.timeout) as exc:
        raise BrainError("The local model took too long to respond. Please try again.") from exc
    except (error.URLError, ConnectionError, OSError) as exc:
        raise BrainError(
            "I can't connect to Ollama. Open Ollama on your PC and try again. "
            "If you haven't installed it, follow the README setup steps."
        ) from exc
    except (ValueError, TypeError, AttributeError) as exc:
        raise BrainError("Ollama returned an unexpected response. Please try again.") from exc
