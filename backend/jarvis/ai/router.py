from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from ..automation.desktop import DesktopAutomation
from ..automation.tools import ToolExecutor
from ..configuration.config import ConfigManager
from ..memory.store import MemoryStore
from ..telemetry.system import SystemTelemetry
from ..weather.service import WeatherService


class CommandRouter:
    def __init__(self, config: ConfigManager, store: MemoryStore, telemetry: SystemTelemetry, weather: WeatherService) -> None:
        self.config = config
        self.store = store
        self.telemetry = telemetry
        self.weather = weather
        self.desktop = DesktopAutomation()
        self.executor = ToolExecutor(config, store, telemetry, weather)

    def address(self) -> str:
        return self.config.get().get("form_of_address") or "Sir"

    async def route(self, message: str) -> dict[str, Any] | None:
        text = message.strip()
        lower = text.lower()
        address = self.address()
        if re.fullmatch(r"(?:jarvis,?\s+)?(?:are you there|hello|hi|good morning|good evening)[?!]?", lower):
            return {"response": f"Always, {address}. How may I assist you?", "source": "router", "tools": []}
        if re.fullmatch(r"(?:what time is it|time)", lower):
            return {"response": f"It is {datetime.now().astimezone().strftime('%H:%M')}, {address}.", "source": "router", "tools": []}
        if re.fullmatch(r"(?:what is the date|today's date|date)", lower):
            return {"response": f"Today is {datetime.now().astimezone().strftime('%A, %d %B %Y')}, {address}.", "source": "router", "tools": []}
        if "battery" in lower and ("percent" in lower or "status" in lower or "percentage" in lower):
            status = self.telemetry.snapshot()
            if status["battery_percent"] is None:
                response = f"This computer does not report a battery, {address}."
            else:
                response = f"Your battery is at {status['battery_percent']} percent, {address}."
            return {"response": response, "source": "router", "tools": [{"name": "get_battery_status", "result": status}]}
        if lower.startswith(("open ", "launch ")):
            name = re.sub(r"^(?:open|launch)\s+", "", lower).strip()
            result = self.desktop.open_application(name)
            if result.get("success"):
                return {"response": f"Opening {name.title()}, {address}.", "source": "router", "tools": [{"name": "open_application", "result": result}]}
            if "not in the allowlist" not in str(result.get("error", "")):
                return {"response": f"I could not open {name}, {address}: {result.get('error')}", "source": "router", "tools": [{"name": "open_application", "result": result}]}
        if lower.startswith("remember that"):
            content = text[len("remember that"):].strip(" .,!")
            if content:
                memory = self.store.add_memory(content, "personal")
                return {"response": f"I will remember that, {address}.", "source": "router", "tools": [{"name": "save_memory", "result": memory}]}
        if lower.startswith(("what do you remember", "what do you remember about")):
            query = re.sub(r"^what do you remember(?: about)?\s*", "", lower).strip()
            memories = self.store.list_memories(query)
            if memories:
                response = "I remember: " + "; ".join(item["content"] for item in memories[:5]) + f", {address}."
            else:
                response = f"I do not have a matching memory, {address}."
            return {"response": response, "source": "router", "tools": [{"name": "recall_memory", "result": memories}]}
        if lower.startswith("media ") or lower in {"pause music", "play music", "next track", "previous track"}:
            action = {"pause music": "pause", "play music": "play", "next track": "next", "previous track": "previous"}.get(lower, lower.replace("media ", ""))
            result = self.desktop.media_control(action)
            return {"response": f"Media command sent, {address}." if result.get("success") else f"Media control is unavailable: {result.get('error')}", "source": "router", "tools": [{"name": "media_control", "result": result}]}
        if lower in {"/vitals", "system status", "how is my system performing"}:
            status = self.telemetry.snapshot()
            response = f"Processor {status['cpu_percent']} percent, memory {status['memory_percent']} percent, Sir." if address == "Sir" else f"Processor {status['cpu_percent']} percent, memory {status['memory_percent']} percent, {address}."
            return {"response": response, "source": "router", "tools": [{"name": "get_system_status", "result": status}]}
        if lower == "/weather":
            try:
                weather = await self.weather.current(self.config.get()["weather_location"], self.config.get()["temperature_unit"])
                response = f"It is {weather['temperature']} degrees in {weather['location']}, {address}."
            except Exception as error:
                response = f"Weather is unavailable: {error}"
            return {"response": response, "source": "router", "tools": []}
        if lower == "/help":
            return {"response": "Try ‘open Visual Studio Code’, ‘remember that…’, ‘/weather’, ‘/vitals’, or ask me to build and debug a program.", "source": "router", "tools": []}
        return None
