from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any
from urllib import request


@dataclass(slots=True)
class OllamaStatus:
    online: bool
    model_available: bool
    models: list[str] = field(default_factory=list)
    message: str = ""


def _get_json(url: str, timeout: float) -> dict[str, Any]:
    req = request.Request(url, method="GET")
    with request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _post_json(url: str, payload: dict[str, Any], timeout: float) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    req = request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def list_models(endpoint: str, timeout: float = 5.0) -> list[str]:
    base = endpoint.rsplit("/api/", 1)[0]
    data = _get_json(f"{base}/api/tags", timeout)
    models: list[str] = []
    for item in data.get("models", []):
        name = item.get("name")
        if isinstance(name, str) and name:
            models.append(name)
    return models


def check_status(endpoint: str, model: str, timeout: float = 5.0) -> OllamaStatus:
    try:
        models = list_models(endpoint, timeout=timeout)
    except Exception as exc:
        return OllamaStatus(online=False, model_available=False, message=str(exc))

    normalized = model.lower()
    available = any(candidate.lower() == normalized for candidate in models)
    message = "online"
    if not available:
        message = f"model {model} not found"
    return OllamaStatus(online=True, model_available=available, models=models, message=message)


def generate_text(
    endpoint: str,
    model: str,
    prompt: str,
    timeout: float = 60.0,
    temperature: float = 0.2,
) -> str:
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": temperature,
        },
    }
    data = _post_json(endpoint, payload, timeout)
    return str(data.get("response") or "").strip()
