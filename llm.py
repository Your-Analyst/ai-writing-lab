import time
from typing import Tuple, Dict, Any, List

import requests

from config import OLLAMA_HOST


def ollama_tags() -> Dict[str, Any]:
    r = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=10)
    r.raise_for_status()
    return r.json()


def call_ollama_chat(model: str, system: str, user: str, num_predict: int = 220) -> Tuple[str, int]:
    start = time.time()
    url = f"{OLLAMA_HOST}/api/chat"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "stream": False,
        "options": {"temperature": 0.4, "num_predict": int(num_predict)},
    }
    r = requests.post(url, json=payload, timeout=300)
    r.raise_for_status()
    data = r.json()
    latency_ms = int((time.time() - start) * 1000)
    content = ((data.get("message") or {}).get("content")) if isinstance(data, dict) else ""
    return (content or "").strip(), latency_ms