from __future__ import annotations

import json
from typing import Any, AsyncIterator

import httpx


class OllamaError(RuntimeError):
    pass


class OllamaClient:
    def __init__(self, base_url: str, model: str, context_length: int = 8192, temperature: float = 0.2, response_length: int = 512) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.context_length = context_length
        self.temperature = temperature
        self.response_length = response_length

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=httpx.Timeout(120, connect=5))

    async def status(self) -> dict[str, Any]:
        try:
            async with self._client() as client:
                version = await client.get(f"{self.base_url}/api/version")
                tags = await client.get(f"{self.base_url}/api/tags")
            return {
                "connected": version.status_code == 200 and tags.status_code == 200,
                "version": version.json().get("version") if version.status_code == 200 else None,
                "models": [item.get("name") for item in tags.json().get("models", [])] if tags.status_code == 200 else [],
                "selected_model": self.model,
            }
        except (httpx.HTTPError, ValueError) as error:
            return {"connected": False, "models": [], "selected_model": self.model, "error": str(error)}

    async def chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.response_length,
                "num_ctx": self.context_length,
            },
        }
        if tools:
            payload["tools"] = tools
        try:
            async with self._client() as client:
                response = await client.post(f"{self.base_url}/api/chat", json=payload)
                response.raise_for_status()
                return response.json()
        except (httpx.HTTPError, ValueError) as error:
            raise OllamaError(str(error)) from error

    async def stream_chat(self, messages: list[dict[str, Any]]) -> AsyncIterator[str]:
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.response_length,
                "num_ctx": self.context_length,
            },
        }
        try:
            async with self._client() as client:
                async with client.stream("POST", f"{self.base_url}/api/chat", json=payload) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line:
                            continue
                        chunk = json.loads(line)
                        if chunk.get("done"):
                            break
                        content = chunk.get("message", {}).get("content", "")
                        if content:
                            yield content
        except (httpx.HTTPError, ValueError, json.JSONDecodeError) as error:
            raise OllamaError(str(error)) from error
