from __future__ import annotations

import base64
import importlib.util
import tempfile
from pathlib import Path
from typing import Any


class VoiceService:
    def __init__(self, data_dir: str | Path) -> None:
        self.data_dir = Path(data_dir)
        self.models_dir = self.data_dir / "models"
        self.voices_dir = self.data_dir / "voices"
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.voices_dir.mkdir(parents=True, exist_ok=True)
        self._whisper = None
        self._piper_voices: dict[str, Any] = {}

    def status(self) -> dict[str, Any]:
        return {
            "faster_whisper_installed": importlib.util.find_spec("faster_whisper") is not None,
            "piper_installed": importlib.util.find_spec("piper") is not None,
            "whisper_model": "small.en",
            "piper_voice": "en_GB-alan-medium",
            "continuous_wake_word": False,
            "wake_word_note": "Push-to-talk is available; continuous wake-word audio streaming requires an additional local audio service.",
        }

    def _load_whisper(self) -> Any:
        if importlib.util.find_spec("faster_whisper") is None:
            raise RuntimeError("Faster-Whisper is not installed in this runtime")
        if self._whisper is None:
            from faster_whisper import WhisperModel

            self._whisper = WhisperModel("small.en", device="cpu", compute_type="int8", download_root=str(self.models_dir))
        return self._whisper

    def transcribe(self, audio_base64: str, extension: str = ".webm") -> dict[str, Any]:
        try:
            audio = base64.b64decode(audio_base64, validate=True)
        except (ValueError, TypeError) as error:
            raise ValueError("Invalid audio data") from error
        if not audio or len(audio) > 25_000_000:
            raise ValueError("Audio is empty or exceeds the 25 MB limit")
        suffix = extension if extension.startswith(".") and len(extension) < 12 else ".webm"
        with tempfile.NamedTemporaryFile(suffix=suffix, dir=self.models_dir, delete=False) as handle:
            handle.write(audio)
            audio_path = Path(handle.name)
        try:
            model = self._load_whisper()
            segments, _ = model.transcribe(str(audio_path), language="en", vad_filter=True)
            text = " ".join(segment.text.strip() for segment in segments).strip()
            return {"success": True, "text": text}
        finally:
            audio_path.unlink(missing_ok=True)

    def _load_piper(self, voice_name: str) -> Any:
        if importlib.util.find_spec("piper") is None:
            raise RuntimeError("Piper TTS is not installed in this runtime")
        if voice_name not in self._piper_voices:
            model_path = self.voices_dir / f"{voice_name}.onnx"
            config_path = self.voices_dir / f"{voice_name}.onnx.json"
            if not model_path.exists() or not config_path.exists():
                raise RuntimeError(f"Piper voice model '{voice_name}' is not installed")
            from piper import PiperVoice

            self._piper_voices[voice_name] = PiperVoice.load(str(model_path), str(config_path))
        return self._piper_voices[voice_name]

    def synthesize(self, text: str, voice_name: str = "en_GB-alan-medium") -> bytes:
        if not text.strip() or len(text) > 4000:
            raise ValueError("Speech text must contain between 1 and 4000 characters")
        voice = self._load_piper(voice_name)
        with tempfile.NamedTemporaryFile(suffix=".wav", dir=self.voices_dir, delete=False) as handle:
            output_path = Path(handle.name)
        try:
            with output_path.open("wb") as output:
                voice.synthesize_wav(text, output)
            return output_path.read_bytes()
        finally:
            output_path.unlink(missing_ok=True)
