"""Cliente LLM único para Gemini, Groq u OpenRouter (todos compatibles con el SDK de OpenAI)."""
import json
import os
import sys
import time
from pathlib import Path

import console

console.configure()

ROOT = Path(__file__).resolve().parent.parent

_TRANSIENT = ("429", "500", "502", "503", "504", "rate", "overloaded",
              "unavailable", "timeout", "temporarily", "connection")
_FATAL = ("404", "401", "403", "invalid api key", "incorrect api key", "not found")
_QUOTA = ("limit: 0", "per day", "daily quota", "resource_exhausted")


class LLMError(RuntimeError):
    """Error de proveedor con contexto suficiente para actuar."""

    def __init__(self, provider, model, attempts, cause, quota=False):
        self.provider = provider
        self.model = model
        self.attempts = attempts
        self.cause = cause
        self.quota = quota
        if quota:
            message = (f"Cuota agotada o modelo sin acceso en {provider}/{model}.\n"
                       f"{cause[:300]}\n"
                       f"Ejecuta `python tools/agent.py models {provider}` y actualiza el campo "
                       f"`model` de config.json.")
        else:
            message = f"{provider}/{model} falló tras {attempts} intento(s): {cause[:300]}"
        super().__init__(message)


def load_env():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def load_config():
    return json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def has_key(provider_name):
    load_env()
    cfg = load_config()["providers"][provider_name]
    return bool(os.environ.get(cfg["api_key_env"]))


def _provider_cfg(provider_name):
    cfg = load_config()["providers"].get(provider_name)
    if not cfg:
        sys.exit(f"Proveedor '{provider_name}' no existe en config.json")
    return cfg


def _client(provider_name):
    from openai import OpenAI
    load_env()
    full = load_config()
    cfg = full["providers"].get(provider_name)
    if not cfg:
        sys.exit(f"Proveedor '{provider_name}' no existe en config.json")
    key = os.environ.get(cfg["api_key_env"])
    if not key:
        raise LLMError(provider_name, cfg["model"], 0,
                       f"Falta {cfg['api_key_env']}. Copia .env.example a .env y pega tu clave.")
    timeout = cfg.get("timeout_seconds", full.get("timeout_seconds", 30))
    return OpenAI(base_url=cfg["base_url"], api_key=key,
                  timeout=timeout, max_retries=0), cfg


def _is_quota(message):
    low = message.lower()
    return "limit: 0" in low or ("429" in low and "quota" in low) or any(q in low for q in _QUOTA)


def _is_fatal(message):
    low = message.lower()
    return any(f in low for f in _FATAL)


def _is_transient(message):
    low = message.lower()
    return any(t in low for t in _TRANSIENT)


def chat(provider_name, messages, temperature=0.3, max_retries=1, model=None):
    client, cfg = _client(provider_name)
    candidates = [model] if model else [cfg["model"]] + list(cfg.get("fallbacks", []))
    errors = []
    for index, candidate in enumerate(candidates):
        for attempt in range(max_retries + 1):
            try:
                r = client.chat.completions.create(
                    model=candidate, messages=messages, temperature=temperature
                )
                return r.choices[0].message.content or ""
            except Exception as e:  # noqa: BLE001
                msg = str(e)
                if _is_quota(msg):
                    raise LLMError(provider_name, candidate, attempt + 1, msg, quota=True) from e
                if _is_fatal(msg) or not _is_transient(msg):
                    raise LLMError(provider_name, candidate, attempt + 1, msg) from e
                errors.append(f"{candidate}: {msg[:180]}")
                if attempt < max_retries:
                    delay = min(2 ** attempt, 2)
                    console.safe_print(f"  ⏳ {provider_name}/{candidate}: {msg[:100]}... reintentando en {delay}s")
                    time.sleep(delay)
                elif index < len(candidates) - 1:
                    console.safe_print(f"  ⚠ {provider_name}/{candidate}: agotado; probando fallback")
    raise LLMError(provider_name, ", ".join(candidates), max_retries + 1, " | ".join(errors[-3:]))


def list_models(provider_name):
    client, _ = _client(provider_name)
    return sorted(m.id for m in client.models.list())
