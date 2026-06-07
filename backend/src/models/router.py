"""
ASSIST OS — Model Router (Step 9)
Intelligently routes prompts across all available LLM providers.
Priority: Groq (speed) → Gemini (context) → GitHub Models → OpenRouter → Ollama (local).
"""
import os
import httpx
from typing import Literal

# Provider configs
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
GITHUB_MODEL = os.getenv("GITHUB_MODEL", "gpt-4o")
OPENROUTER_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.2-3b-instruct:free")
HF_API_KEY = os.getenv("HF_API_KEY", "")

Provider = Literal["ollama", "groq", "gemini", "github", "openrouter", "huggingface", "auto"]


async def _ollama(prompt: str, system: str = "") -> str:
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    async with httpx.AsyncClient(timeout=120) as c:
        r = await c.post(f"{OLLAMA_HOST}/api/chat", json={"model": OLLAMA_MODEL, "messages": msgs, "stream": False})
        r.raise_for_status()
        return r.json()["message"]["content"]


async def _groq(prompt: str, system: str = "") -> str:
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY not set")
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
            json={"model": GROQ_MODEL, "messages": msgs, "max_tokens": 2048},
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


async def _gemini(prompt: str, system: str = "") -> str:
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY not set")
    full = f"{system}\n\n{prompt}" if system else prompt
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
            params={"key": GEMINI_API_KEY},
            json={"contents": [{"parts": [{"text": full}]}], "generationConfig": {"maxOutputTokens": 2048}},
        )
        r.raise_for_status()
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]


async def _github_models(prompt: str, system: str = "") -> str:
    """GitHub Models — free OpenAI-compatible API with Personal Access Token."""
    if not GITHUB_TOKEN:
        raise ValueError("GITHUB_TOKEN not set")
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.post(
            "https://models.inference.ai.azure.com/chat/completions",
            headers={"Authorization": f"Bearer {GITHUB_TOKEN}"},
            json={"model": GITHUB_MODEL, "messages": msgs, "max_tokens": 2048},
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


async def _openrouter(prompt: str, system: str = "") -> str:
    """OpenRouter free tier — access to many free models."""
    if not OPENROUTER_KEY:
        raise ValueError("OPENROUTER_API_KEY not set")
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_KEY}",
                "HTTP-Referer": "http://localhost:8000",
                "X-Title": "ASSIST OS",
            },
            json={"model": OPENROUTER_MODEL, "messages": msgs},
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


async def _huggingface(prompt: str, system: str = "") -> str:
    if not HF_API_KEY:
        raise ValueError("HF_API_KEY not set")
    full = f"{system}\n\n{prompt}" if system else prompt
    async with httpx.AsyncClient(timeout=60) as c:
        r = await c.post(
            "https://api-inference.huggingface.co/models/mistralai/Mixtral-8x7B-Instruct-v0.1",
            headers={"Authorization": f"Bearer {HF_API_KEY}"},
            json={"inputs": full, "parameters": {"max_new_tokens": 512}},
        )
        r.raise_for_status()
        result = r.json()
        if isinstance(result, list):
            return result[0].get("generated_text", "")
        return str(result)


_PROVIDER_MAP = {
    "groq": _groq,
    "gemini": _gemini,
    "github": _github_models,
    "openrouter": _openrouter,
    "huggingface": _huggingface,
    "ollama": _ollama,
}

_AUTO_PRIORITY = ["groq", "gemini", "github", "openrouter", "huggingface", "ollama"]


async def route(
    prompt: str,
    system: str = "",
    provider: Provider = "auto",
) -> dict:
    """
    Routes a prompt to the best available provider.
    'auto' tries providers in priority order until one succeeds.
    Always falls back to Ollama as the final option.
    """
    if provider == "auto":
        for p in _AUTO_PRIORITY:
            try:
                text = await _PROVIDER_MAP[p](prompt, system)
                return {"response": text, "provider": p, "fallback": p != _AUTO_PRIORITY[0]}
            except Exception:
                continue
        return {"response": "All providers failed.", "provider": "none", "error": True}

    try:
        fn = _PROVIDER_MAP.get(provider, _ollama)
        text = await fn(prompt, system)
        return {"response": text, "provider": provider}
    except Exception as e:
        # Fallback to Ollama
        try:
            text = await _ollama(prompt, system)
            return {"response": text, "provider": "ollama", "fallback": True, "original_error": str(e)}
        except Exception as e2:
            return {"response": "", "provider": "none", "error": str(e2)}


def provider_status() -> list[dict]:
    return [
        {"provider": "ollama",      "model": OLLAMA_MODEL,      "ready": True,                  "note": "Local · Always free"},
        {"provider": "groq",        "model": GROQ_MODEL,        "ready": bool(GROQ_API_KEY),     "note": "14,400 req/day free"},
        {"provider": "gemini",      "model": GEMINI_MODEL,      "ready": bool(GEMINI_API_KEY),   "note": "1,500 req/day free"},
        {"provider": "github",      "model": GITHUB_MODEL,      "ready": bool(GITHUB_TOKEN),     "note": "GPT-4o free via PAT"},
        {"provider": "openrouter",  "model": OPENROUTER_MODEL,  "ready": bool(OPENROUTER_KEY),   "note": "Free tier models"},
        {"provider": "huggingface", "model": "Mixtral-8x7B",    "ready": bool(HF_API_KEY),       "note": "Free inference API"},
    ]
