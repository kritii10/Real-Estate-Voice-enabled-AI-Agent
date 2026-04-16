from __future__ import annotations

import tempfile
from functools import lru_cache
from pathlib import Path


class VoiceTranscriptionError(RuntimeError):
    pass


def save_temp_audio(audio_bytes: bytes, output_path: Path):
    output_path.write_bytes(audio_bytes)


@lru_cache(maxsize=1)
def _load_whisper_model():
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise VoiceTranscriptionError(
            "Speech transcription dependency is missing. Install requirements to enable voice input."
        ) from exc

    # Small model is a good V1 trade-off for latency and accuracy.
    return WhisperModel("small", device="cpu", compute_type="int8")


def transcribe_audio(audio_bytes: bytes | None, language: str = "en") -> str:
    if not audio_bytes:
        return ""

    model = _load_whisper_model()

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=True) as temp_audio:
        temp_audio.write(audio_bytes)
        temp_audio.flush()
        segments, _ = model.transcribe(
            temp_audio.name,
            language=language,
            beam_size=5,
            vad_filter=True,
        )
        transcript = " ".join(segment.text.strip() for segment in segments).strip()

    if not transcript:
        raise VoiceTranscriptionError(
            "I could not detect clear speech in that recording. Please try again or type your inquiry."
        )

    return transcript
