from __future__ import annotations

import json
from typing import Any, AsyncIterator

from ..automation.tools import TOOL_SCHEMAS, ToolExecutor
from ..configuration.config import ConfigManager
from ..memory.store import MemoryStore
from ..telemetry.system import SystemTelemetry
from ..weather.service import WeatherService
from .ollama import OllamaClient, OllamaError
from .router import CommandRouter


SYSTEM_PROMPT = """You are J.A.R.V.I.S. (Just A Rather Very Intelligent System), a calm, professional, slightly witty local AI assistant.
Address the user as Sir by default, or use the configured form of address. Be concise and honest. Never claim an action succeeded unless a tool confirms it.
You can help design, write, debug, refactor, test, and explain software. Use the available coding tools when the user asks you to change files or run tests.
Do not expose hidden reasoning. Do not execute destructive commands. Ask for confirmation before destructive or disruptive actions.
"""


class AIService:
    def __init__(self, config: ConfigManager, store: MemoryStore, telemetry: SystemTelemetry, weather: WeatherService) -> None:
        self.config = config
        self.store = store
        self.telemetry = telemetry
        self.weather = weather
        self.router = CommandRouter(config, store, telemetry, weather)
        self.executor = ToolExecutor(config, store, telemetry, weather)
        self.client = self._make_client()

    def _make_client(self) -> OllamaClient:
        settings = self.config.get()
        return OllamaClient(
            settings["ollama_url"],
            settings["model"],
            int(settings["context_length"]),
            float(settings["temperature"]),
            int(settings["response_length"]),
        )

    def refresh_client(self) -> None:
        self.client = self._make_client()

    def _messages(self, message: str) -> list[dict[str, Any]]:
        history = self.store.conversation_history(20)
        messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(history)
        messages.append({"role": "user", "content": message})
        return messages

    def _tools(self) -> list[dict[str, Any]]:
        build_mode = bool(self.config.get().get("build_mode"))
        allowed = {
            "get_system_status", "get_battery_status", "get_current_time", "get_current_date",
            "save_memory", "recall_memory", "delete_memory", "create_note", "create_reminder",
            "list_reminders", "get_weather", "set_volume",
        }
        if build_mode:
            allowed.update({"list_files", "read_file", "write_file", "search_code", "run_command"})
        return [schema for schema in TOOL_SCHEMAS if schema["function"]["name"] in allowed]

    async def respond(self, message: str) -> dict[str, Any]:
        routed = await self.router.route(message)
        if routed is not None:
            self.store.add_conversation("user", message)
            self.store.add_conversation("assistant", routed["response"])
            return routed
        messages = self._messages(message)
        tools = self._tools()
        tool_results: list[dict[str, Any]] = []
        try:
            for _ in range(5):
                response = await self.client.chat(messages, tools)
                assistant_message = response.get("message", {})
                calls = assistant_message.get("tool_calls") or []
                if not calls:
                    content = assistant_message.get("content", "").strip()
                    if not content:
                        content = "I could not generate a response. Please try again."
                    self.store.add_conversation("user", message)
                    self.store.add_conversation("assistant", content)
                    return {"response": content, "source": "ollama", "tools": tool_results}
                messages.append(assistant_message)
                for call in calls:
                    function = call.get("function", {})
                    name = function.get("name", "")
                    arguments = function.get("arguments", {})
                    if isinstance(arguments, str):
                        try:
                            arguments = json.loads(arguments)
                        except json.JSONDecodeError:
                            arguments = {}
                    result = await self.executor.execute(name, arguments)
                    tool_results.append({"name": name, "arguments": arguments, "result": result})
                    messages.append({"role": "tool", "tool_name": name, "content": json.dumps(result)})
            return {"response": "I reached the tool-step limit. Please narrow the request and try again.", "source": "ollama", "tools": tool_results}
        except OllamaError as error:
            return {"response": f"Ollama is unavailable: {error}. Start Ollama and verify the selected model.", "source": "error", "tools": tool_results}

    async def stream_response(self, message: str) -> AsyncIterator[dict[str, Any]]:
        result = await self.respond(message)
        content = result.get("response", "")
        for offset in range(0, len(content), 24):
            yield {"type": "delta", "data": {"content": content[offset:offset + 24]}}
        yield {"type": "result", "data": result}
