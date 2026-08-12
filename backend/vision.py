"""
Captures screen or webcam frames and sends them to a local vision-capable
Ollama model for description/analysis. No cloud API required.

Needs a vision-capable model pulled locally, e.g.: ollama pull llava
Set OLLAMA_VISION_MODEL in .env if you use a different one.
"""
import os
import base64
import httpx
import mss
import cv2
from io import BytesIO
from PIL import Image

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_VISION_MODEL = os.getenv("OLLAMA_VISION_MODEL", "llava")

def capture_screen() -> bytes:
    with mss.mss() as sct:
        monitor = sct.monitors[1]
        shot = sct.grab(monitor)
        img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=70)
        return buf.getvalue()

def capture_webcam() -> bytes:
    cam = cv2.VideoCapture(0)
    ok, frame = cam.read()
    cam.release()
    if not ok:
        raise RuntimeError("Could not access webcam")
    ok, buf = cv2.imencode(".jpg", frame)
    return buf.tobytes()

async def analyze_image(image_bytes: bytes, prompt: str) -> str:
    b64_image = base64.b64encode(image_bytes).decode("utf-8")
    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(
            f"{OLLAMA_HOST}/api/chat",
            json={
                "model": OLLAMA_VISION_MODEL,
                "messages": [{"role": "user", "content": prompt, "images": [b64_image]}],
                "stream": False
            }
        )
        resp.raise_for_status()
        return resp.json()["message"]["content"]
