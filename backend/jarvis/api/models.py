from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)


class ConfigUpdate(BaseModel):
    values: dict[str, Any]


class MemoryCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    category: str = Field(default="general", max_length=80)
    pinned: bool = False


class MemoryUpdate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    category: str = Field(default="general", max_length=80)
    pinned: bool = False


class ReminderCreate(BaseModel):
    content: str = Field(min_length=1, max_length=1000)
    remind_at: str = Field(min_length=1, max_length=100)


class NoteCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(default="", max_length=20000)


class WeatherRequest(BaseModel):
    location: str | None = None
    unit: str = "celsius"


class VisionRequest(BaseModel):
    image: str = Field(min_length=1)


class TranscribeRequest(BaseModel):
    audio: str = Field(min_length=1)
    extension: str = ".webm"


class SpeakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    voice: str = "en_GB-alan-medium"


class ImportRequest(BaseModel):
    payload: str
