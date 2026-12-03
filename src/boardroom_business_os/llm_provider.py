"""Configurable OpenAI-compatible model provider. No credentials are stored in code."""

from __future__ import annotations

import os
from typing import Protocol

import httpx


class ProviderConfigurationError(RuntimeError):
    """Raised when model provider configuration is missing or invalid."""


class ProviderRequestError(RuntimeError):
    """Raised when the remote provider cannot return a usable completion."""


class ModelProvider(Protocol):
    name: str
    model: str

    async def complete(self, *, agent_id: str, system_prompt: str, user_prompt: str) -> str:
        ...


class OpenAICompatibleProvider:
    """Minimal adapter for a chat-completions-compatible endpoint."""

    name = "openai-compatible"

    def __init__(self, *, base_url: str, api_key: str, model: str, timeout_seconds: float = 90.0):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds

    @classmethod
    def from_environment(cls) -> "OpenAICompatibleProvider":
        api_key = os.getenv("BBOS_LLM_API_KEY") or os.getenv("OPENAI_API_KEY")
        model = os.getenv("BBOS_LLM_MODEL")
        if not api_key:
            raise ProviderConfigurationError("Set BBOS_LLM_API_KEY or OPENAI_API_KEY to enable agent workflows.")
        if not model:
            raise ProviderConfigurationError("Set BBOS_LLM_MODEL to the model identifier enabled for your account.")
        base_url = os.getenv("BBOS_LLM_BASE_URL", "https://api.openai.com/v1")
        try:
            timeout = float(os.getenv("BBOS_LLM_TIMEOUT_SECONDS", "90"))
        except ValueError as exc:
            raise ProviderConfigurationError("BBOS_LLM_TIMEOUT_SECONDS must be numeric.") from exc
        return cls(base_url=base_url, api_key=api_key, model=model, timeout_seconds=timeout)

    async def complete(self, *, agent_id: str, system_prompt: str, user_prompt: str) -> str:
        endpoint = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.post(
                    endpoint,
                    headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
            content = data["choices"][0]["message"]["content"]
            if not isinstance(content, str) or not content.strip():
                raise ProviderRequestError(f"Provider returned empty content for agent {agent_id}.")
            return content.strip()
        except ProviderRequestError:
            raise
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
            # Deliberately omit request headers, key and response body from the error.
            raise ProviderRequestError(f"Model request failed for agent {agent_id}: {type(exc).__name__}.") from exc
