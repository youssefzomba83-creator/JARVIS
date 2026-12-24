from __future__ import annotations

import asyncio
import importlib.util
from contextlib import asynccontextmanager
import os
from pathlib import Path
from typing import Any, AsyncIterator

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, StreamingResponse

from .. import __version__
from ..ai.service import AIService
from ..audio.voice import VoiceService
from ..configuration.config import ConfigManager
from ..memory.store import MemoryStore
from ..telemetry.system import SystemTelemetry
from ..vision.hands import HandTrackingService
from ..weather.service import WeatherError, WeatherService
from . import models


def create_app(data_dir: str | Path | None = None) -> FastAPI:
    config = ConfigManager(data_dir)
    config.update({})
    store = MemoryStore(config.data_dir)
    telemetry = SystemTelemetry()
    weather = WeatherService()
    ai = AIService(config, store, telemetry, weather)
    voice = VoiceService(config.data_dir)
    hands = HandTrackingService()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        hands.close()

    app = FastAPI(title="J.A.R.V.I.S. Local API", version=__version__, docs_url=None, redoc_url=None, lifespan=lifespan)
    app.state.config = config
    app.state.store = store
    app.state.telemetry = telemetry
    app.state.weather = weather
    app.state.ai = ai
    app.state.voice = voice
    app.state.hands = hands
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "app://obsidian", "file://"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def authenticate(request: Any, call_next: Any) -> Response:
        token = os.environ.get("JARVIS_AUTH_TOKEN")
        if token and request.url.path.startswith("/api/") and request.url.path != "/api/health":
            if request.headers.get("authorization") != f"Bearer {token}" and request.headers.get("x-jarvis-token") != token:
                return Response(status_code=401, content="Unauthorized")
        return await call_next(request)

    @app.get("/api/health")
    async def health() -> dict[str, Any]:
        return {"status": "ok", "version": __version__, "service": "jarvis-backend"}

    @app.get("/api/status")
    async def status() -> dict[str, Any]:
        ollama = await ai.client.status()
        return {
            "version": __version__,
            "config": config.get(),
            "telemetry": telemetry.snapshot(),
            "ollama": ollama,
            "voice": voice.status(),
            "vision": hands.status(),
            "workspace": str(config.workspace_path()),
        }

    @app.get("/api/telemetry")
    async def get_telemetry() -> dict[str, Any]:
        return telemetry.snapshot()

    @app.get("/api/config")
    async def get_config() -> dict[str, Any]:
        return config.get()

    @app.patch("/api/config")
    async def update_config(update: models.ConfigUpdate) -> dict[str, Any]:
        try:
            values = config.update(update.values)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        ai.refresh_client()
        store.log("Settings updated")
        return values

    @app.post("/api/config/reset")
    async def reset_config() -> dict[str, Any]:
        ai.refresh_client()
        return config.reset()

    @app.get("/api/memory")
    async def list_memory(query: str = "", category: str = "") -> list[dict[str, Any]]:
        return store.list_memories(query, category)

    @app.post("/api/memory", status_code=201)
    async def create_memory(memory: models.MemoryCreate) -> dict[str, Any]:
        return store.add_memory(memory.content, memory.category, memory.pinned)

    @app.put("/api/memory/{memory_id}")
    async def update_memory(memory_id: int, memory: models.MemoryUpdate) -> dict[str, Any]:
        result = store.update_memory(memory_id, memory.content, memory.category, memory.pinned)
        if result is None:
            raise HTTPException(status_code=404, detail="Memory not found")
        return result

    @app.delete("/api/memory/{memory_id}")
    async def delete_memory(memory_id: int) -> dict[str, bool]:
        if not store.delete_memory(memory_id):
            raise HTTPException(status_code=404, detail="Memory not found")
        return {"success": True}

    @app.post("/api/memory/clear")
    async def clear_memory() -> dict[str, int]:
        return {"deleted": store.clear_memories()}

    @app.get("/api/memory/export")
    async def export_memory() -> Response:
        return Response(content=store.export_data(), media_type="application/json")

    @app.post("/api/memory/import")
    async def import_memory(import_request: models.ImportRequest) -> dict[str, int]:
        try:
            return store.import_data(import_request.payload)
        except (ValueError, KeyError, TypeError) as error:
            raise HTTPException(status_code=400, detail=f"Invalid import: {error}") from error

    @app.get("/api/reminders")
    async def list_reminders(include_completed: bool = True) -> list[dict[str, Any]]:
        return store.list_reminders(include_completed)

    @app.post("/api/reminders", status_code=201)
    async def create_reminder(reminder: models.ReminderCreate) -> dict[str, Any]:
        return store.add_reminder(reminder.content, reminder.remind_at)

    @app.post("/api/reminders/{reminder_id}/complete")
    async def complete_reminder(reminder_id: int) -> dict[str, bool]:
        if not store.complete_reminder(reminder_id):
            raise HTTPException(status_code=404, detail="Reminder not found")
        return {"success": True}

    @app.delete("/api/reminders/{reminder_id}")
    async def delete_reminder(reminder_id: int) -> dict[str, bool]:
        if not store.delete_reminder(reminder_id):
            raise HTTPException(status_code=404, detail="Reminder not found")
        return {"success": True}

    @app.get("/api/notes")
    async def list_notes() -> list[dict[str, Any]]:
        return store.list_notes()

    @app.post("/api/notes", status_code=201)
    async def create_note(note: models.NoteCreate) -> dict[str, Any]:
        return store.add_note(note.title, note.content)

    @app.delete("/api/notes/{note_id}")
    async def delete_note(note_id: int) -> dict[str, bool]:
        if not store.delete_note(note_id):
            raise HTTPException(status_code=404, detail="Note not found")
        return {"success": True}

    @app.get("/api/activity")
    async def activity(limit: int = 100) -> list[dict[str, Any]]:
        return store.activity(min(max(limit, 1), 500))

    @app.get("/api/weather")
    async def get_weather(location: str | None = None, unit: str = "celsius") -> dict[str, Any]:
        try:
            return await weather.current(location or config.get()["weather_location"], unit)
        except (WeatherError, ValueError) as error:
            raise HTTPException(status_code=502, detail=str(error)) from error

    @app.get("/api/weather/search")
    async def search_weather(location: str) -> list[dict[str, Any]]:
        try:
            return await weather.geocode(location)
        except Exception as error:
            raise HTTPException(status_code=502, detail=str(error)) from error

    @app.post("/api/chat")
    async def chat(chat_request: models.ChatRequest) -> dict[str, Any]:
        return await ai.respond(chat_request.message)

    @app.post("/api/chat/stream")
    async def chat_stream(chat_request: models.ChatRequest) -> StreamingResponse:
        async def events() -> AsyncIterator[str]:
            import json

            async for event in ai.stream_response(chat_request.message):
                yield json.dumps(event) + "\n"

        return StreamingResponse(events(), media_type="application/x-ndjson")

    @app.post("/api/tools/{tool_name}")
    async def execute_tool(tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        return await ai.executor.execute(tool_name, arguments)

    @app.get("/api/applications")
    async def applications() -> dict[str, Any]:
        return {"success": True, "applications": ai.executor.desktop.list_applications()}

    @app.get("/api/voice/status")
    async def voice_status() -> dict[str, Any]:
        return voice.status()

    @app.post("/api/voice/transcribe")
    async def transcribe(request: models.TranscribeRequest) -> dict[str, Any]:
        try:
            return voice.transcribe(request.audio, request.extension)
        except Exception as error:
            raise HTTPException(status_code=503, detail=str(error)) from error

    @app.post("/api/voice/speak")
    async def speak(request: models.SpeakRequest) -> Response:
        try:
            audio = voice.synthesize(request.text, request.voice)
        except Exception as error:
            raise HTTPException(status_code=503, detail=str(error)) from error
        return Response(content=audio, media_type="audio/wav")

    @app.post("/api/vision/gesture")
    async def vision_gesture(request: models.VisionRequest) -> dict[str, Any]:
        try:
            return hands.recognize(request.image)
        except Exception as error:
            raise HTTPException(status_code=503, detail=str(error)) from error

    @app.get("/api/diagnostics")
    async def diagnostics() -> dict[str, Any]:
        ollama = await ai.client.status()
        checks = [
            {"name": "Backend service", "passed": True, "detail": "FastAPI is responding"},
            {"name": "SQLite database", "passed": store.path.exists(), "detail": str(store.path)},
            {"name": "Configuration", "passed": config.path.exists(), "detail": str(config.path)},
            {"name": "Workspace", "passed": config.workspace_path().exists(), "detail": str(config.workspace_path())},
            {"name": "Ollama", "passed": ollama["connected"], "detail": ollama.get("error") or f"{len(ollama['models'])} installed models"},
            {"name": "Faster-Whisper", "passed": importlib.util.find_spec("faster_whisper") is not None, "detail": "Optional voice dependency"},
            {"name": "Piper TTS", "passed": importlib.util.find_spec("piper") is not None, "detail": "Optional voice dependency and voice model required"},
            {"name": "OpenCV", "passed": importlib.util.find_spec("cv2") is not None, "detail": "Optional camera dependency"},
            {"name": "MediaPipe", "passed": importlib.util.find_spec("mediapipe") is not None, "detail": "Optional hand-tracking dependency"},
        ]
        return {"checks": checks, "passed": sum(check["passed"] for check in checks), "total": len(checks)}

    @app.websocket("/ws")
    async def telemetry_socket(websocket: WebSocket) -> None:
        token = os.environ.get("JARVIS_AUTH_TOKEN")
        if token and websocket.query_params.get("token") != token:
            await websocket.close(code=4401)
            return
        await websocket.accept()
        try:
            while True:
                await websocket.send_json(telemetry.snapshot())
                await asyncio.sleep(2)
        except WebSocketDisconnect:
            return

    return app


app = create_app()
