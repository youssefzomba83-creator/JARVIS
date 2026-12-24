from __future__ import annotations

from pathlib import Path

import pytest

from jarvis.ai.service import AIService
from jarvis.configuration.config import ConfigManager
from jarvis.memory.store import MemoryStore
from jarvis.telemetry.system import SystemTelemetry
from jarvis.weather.service import WeatherService


class FakeOllama:
    def __init__(self) -> None:
        self.calls = 0

    async def chat(self, messages, tools=None):
        self.calls += 1
        if self.calls == 1:
            return {"message": {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": "read_file", "arguments": {"path": "hello.txt"}}}]}}
        return {"message": {"role": "assistant", "content": "The file contains hello."}}


@pytest.mark.asyncio
async def test_ollama_tool_loop_executes_workspace_reader(tmp_path: Path) -> None:
    data = tmp_path / "data"
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "hello.txt").write_text("hello", encoding="utf-8")
    config = ConfigManager(data)
    config.update({"workspace": str(workspace), "build_mode": True})
    store = MemoryStore(data)
    service = AIService(config, store, SystemTelemetry(), WeatherService())
    fake = FakeOllama()
    service.client = fake
    result = await service.respond("Please read hello.txt")
    assert result["source"] == "ollama"
    assert result["response"] == "The file contains hello."
    assert result["tools"][0]["result"]["content"] == "hello"
    assert fake.calls == 2


@pytest.mark.asyncio
async def test_streaming_emits_delta_and_result(tmp_path: Path) -> None:
    data = tmp_path / "data"
    config = ConfigManager(data)
    service = AIService(config, MemoryStore(data), SystemTelemetry(), WeatherService())
    events = [event async for event in service.stream_response("Jarvis, are you there?")]
    assert events[-1]["type"] == "result"
    assert any(event["type"] == "delta" for event in events)
