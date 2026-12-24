from __future__ import annotations

import json

from jarvis.memory.store import MemoryStore


def test_store_export_and_import(tmp_path) -> None:
    store = MemoryStore(tmp_path / "one")
    store.add_memory("A persistent fact", "personal", True)
    store.add_reminder("Remember me", "2027-01-01T00:00:00+00:00")
    store.add_note("Title", "Body")
    payload = store.export_data()
    assert json.loads(payload)["memories"][0]["pinned"] is True
    other = MemoryStore(tmp_path / "two")
    counts = other.import_data(payload)
    assert counts == {"memories": 1, "reminders": 1, "notes": 1}
    assert other.list_memories()[0]["content"] == "A persistent fact"
