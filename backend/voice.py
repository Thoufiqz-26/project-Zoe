"""
Handles speech-to-text using local Whisper. Loaded once at startup
since model loading is slow (~seconds) - never reload per-request.
"""
import whisper
import tempfile
import os

model = whisper.load_model("base")

def transcribe(audio_bytes: bytes) -> str:
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name
    try:
        result = model.transcribe(tmp_path, fp16=False)
        return result["text"].strip()
    finally:
        os.remove(tmp_path)
