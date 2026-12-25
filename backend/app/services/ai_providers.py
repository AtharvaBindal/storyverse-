"""Modular AI provider abstraction for Storyverse V1.0.

Primary local provider: Ollama (http://127.0.0.1:11434, zero API key required).
Optional providers: OpenAI-compatible HTTP endpoints (strictly blocked unless
explicit external_consent_given=True is saved by the author).
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from typing import Any


class ProviderError(Exception):
    """Raised when an AI provider is unavailable, misconfigured, or denied consent."""


class BaseAIProvider(ABC):
    provider_name: str = "base"

    @abstractmethod
    def check_status(self) -> dict[str, Any]: ...

    @abstractmethod
    def list_models(self) -> list[str]: ...

    @abstractmethod
    def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        model: str = "",
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> dict[str, Any]: ...


class OllamaProvider(BaseAIProvider):
    provider_name = "ollama"

    def __init__(self, base_url: str = "http://127.0.0.1:11434", timeout: float = 4.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _http_json(self, path: str, payload: dict[str, Any] | None = None, timeout: float | None = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Content-Type": "application/json"} if data is not None else {}
        req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise ProviderError(f"Could not connect to local Ollama at {self.base_url}: {exc.reason}") from exc
        except TimeoutError as exc:
            raise ProviderError(f"Ollama request timed out at {self.base_url}.") from exc
        except json.JSONDecodeError as exc:
            raise ProviderError(f"Invalid JSON returned by Ollama: {exc}") from exc

    def check_status(self) -> dict[str, Any]:
        try:
            data = self._http_json("/api/tags", timeout=2.5)
            models = [str(m.get("name", "")) for m in data.get("models", []) if m.get("name")]
            return {
                "provider": self.provider_name,
                "base_url": self.base_url,
                "available": True,
                "models": models,
                "message": f"Ollama is running with {len(models)} local model(s)." if models else "Ollama is running, but no models are downloaded yet (e.g., run: ollama pull llama3.2:3b).",
            }
        except ProviderError as exc:
            return {
                "provider": self.provider_name,
                "base_url": self.base_url,
                "available": False,
                "models": [],
                "message": f"{exc} Core Storyverse remains 100% usable without Ollama.",
            }

    def list_models(self) -> list[str]:
        return self.check_status()["models"]

    def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        model: str = "",
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> dict[str, Any]:
        if not model:
            models = self.list_models()
            if not models:
                raise ProviderError("No local Ollama model selected or downloaded.")
            model = models[0]
        payload = {
            "model": model,
            "prompt": prompt,
            "system": system_prompt,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        res = self._http_json("/api/generate", payload=payload, timeout=90.0)
        return {
            "provider": self.provider_name,
            "model": model,
            "text": str(res.get("response", "")),
            "done": bool(res.get("done", True)),
        }


class OpenAICompatibleProvider(BaseAIProvider):
    provider_name = "openai_compatible"

    def __init__(self, base_url: str, external_consent_given: bool = False) -> None:
        self.base_url = base_url.rstrip("/")
        self.external_consent_given = external_consent_given

    def _is_local(self) -> bool:
        return self.base_url.startswith("http://127.0.0.1") or self.base_url.startswith("http://localhost")

    def _assert_consent(self) -> None:
        if not self._is_local() and not self.external_consent_given:
            raise ProviderError(
                "Privacy guard blocked external request: explicitly enable external provider consent in AI Settings before sending story data off your computer."
            )

    def check_status(self) -> dict[str, Any]:
        if not self._is_local() and not self.external_consent_given:
            return {
                "provider": self.provider_name,
                "base_url": self.base_url,
                "available": False,
                "models": [],
                "message": "External provider blocked until you grant explicit consent in AI Settings.",
            }
        return {
            "provider": self.provider_name,
            "base_url": self.base_url,
            "available": True,
            "models": [],
            "message": "Endpoint configured (no API key stored inside Storyverse).",
        }

    def list_models(self) -> list[str]:
        return []

    def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        model: str = "",
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> dict[str, Any]:
        self._assert_consent()
        raise ProviderError("Remote OpenAI-compatible generation requires configuring your custom API key header at runtime (never hardcoded in Storyverse).")


def get_provider(provider_type: str, base_url: str, external_consent_given: bool = False) -> BaseAIProvider:
    if provider_type == "ollama":
        return OllamaProvider(base_url=base_url)
    return OpenAICompatibleProvider(base_url=base_url, external_consent_given=external_consent_given)
