from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from jarvis.api.main import create_app
from jarvis.configuration.config import ConfigManager
from jarvis.memory.store import MemoryStore
from jarvis.security.validation import WorkspaceError, WorkspaceGuard
from jarvis.telemetry.system import SystemTelemetry
from jarvis.weather.service import WeatherService


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    with TestClient(create_app(tmp_path / "data")) as test_client:
        yield test_client


def test_health_and_status(client: TestClient) -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    status = client.get("/api/status")
    assert status.status_code == 200
    assert status.json()["config"]["model"] == "qwen3.5:4b"
    assert "cpu_percent" in status.json()["telemetry"]


def test_settings_persist_and_validate(client: TestClient) -> None:
    response = client.patch("/api/config", json={"values": {"form_of_address": "Commander", "build_mode": True}})
    assert response.status_code == 200
    assert response.json()["form_of_address"] == "Commander"
    assert client.get("/api/config").json()["build_mode"] is True
    assert client.patch("/api/config", json={"values": {"not_a_setting": True}}).status_code == 400
    assert client.patch("/api/config", json={"values": {"context_length": "large"}}).status_code == 400
    assert client.patch("/api/config", json={"values": {"temperature": 9}}).status_code == 400


def test_memory_reminders_and_notes(client: TestClient) -> None:
    memory = client.post("/api/memory", json={"content": "My project is compiler design", "category": "project"})
    assert memory.status_code == 201
    memory_id = memory.json()["id"]
    assert client.get("/api/memory", params={"query": "compiler"}).json()[0]["id"] == memory_id
    assert client.put(f"/api/memory/{memory_id}", json={"content": "My project is compilers", "category": "project", "pinned": True}).json()["pinned"] is True
    reminder = client.post("/api/reminders", json={"content": "Study cybersecurity", "remind_at": "2027-01-01T17:00:00+00:00"})
    assert reminder.status_code == 201
    assert len(client.get("/api/reminders").json()) == 1
    note = client.post("/api/notes", json={"title": "Idea", "content": "Build a parser"})
    assert note.status_code == 201
    assert client.get("/api/notes").json()[0]["title"] == "Idea"
    assert client.delete(f"/api/memory/{memory_id}").json()["success"] is True


def test_deterministic_chat_uses_real_telemetry(client: TestClient) -> None:
    response = client.post("/api/chat", json={"message": "Jarvis, are you there?"})
    assert response.status_code == 200
    assert response.json()["source"] == "router"
    assert "Always" in response.json()["response"]
    response = client.post("/api/chat", json={"message": "how is my system performing"})
    assert response.json()["source"] == "router"
    assert "Processor" in response.json()["response"]


def test_workspace_guard_enforces_boundaries(tmp_path: Path) -> None:
    root = tmp_path / "workspace"
    root.mkdir()
    (root / "hello.txt").write_text("hello", encoding="utf-8")
    guard = WorkspaceGuard(root, build_mode=False)
    assert guard.read_file("hello.txt")["content"] == "hello"
    with pytest.raises(WorkspaceError):
        guard.read_file("../secret.txt")
    with pytest.raises(WorkspaceError):
        guard.write_file("new.txt", "not authorized")
    guard.build_mode = True
    assert guard.write_file("new.txt", "created")["bytes_written"] == 7
    with pytest.raises(WorkspaceError):
        guard.write_file("new.txt", "replacement")
    (root / ".env").write_text("SECRET=value", encoding="utf-8")
    with pytest.raises(WorkspaceError):
        guard.read_file(".env")


def test_command_allowlist(tmp_path: Path) -> None:
    guard = WorkspaceGuard(tmp_path, build_mode=True)
    result = guard.run_command("git status")
    assert result["success"] is False  # The temporary directory is not a git repository.
    assert "error" not in result
    with pytest.raises(WorkspaceError, match="not in the safe allowlist"):
        guard.run_command("python -c 'print(1)'")


def test_diagnostics_and_optional_services(client: TestClient) -> None:
    diagnostics = client.get("/api/diagnostics").json()
    assert diagnostics["total"] >= 8
    assert client.get("/api/voice/status").status_code == 200
    assert client.get("/api/status").json()["vision"]["ready"] is False
