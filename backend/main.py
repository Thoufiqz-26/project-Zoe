from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()  # must run BEFORE importing router/vision/agent - they read env vars at import time

from router import route_query
from memory import get_session, append_turn, store_memory, recall_memory
from voice import transcribe
from vision import capture_screen, capture_webcam, analyze_image
from agent import run_agent

app = FastAPI(title="ZOE Orchestrator")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class RouteRequest(BaseModel):
    query: str
    session_id: str = "default"
    mode: str = "auto"   # "local", "cloud", or "auto"

@app.post("/route")
async def route(req: RouteRequest):
    context = get_session(req.session_id)

    recalled = recall_memory(req.query)
    if recalled:
        context = [{"role": "user", "content": f"[recalled context: {' | '.join(recalled)}]"}] + context

    result = await route_query(req.query, context, mode=req.mode)

    # Only remember genuinely successful exchanges - storing errors as fake
    # "history" confuses the model on later turns, since it starts reasoning
    # about failed requests as if they were real conversation.
    if result["handler"] not in ("error", "cloud_error"):
        append_turn(req.session_id, "user", req.query)
        append_turn(req.session_id, "assistant", result["response"])
        store_memory(req.session_id, f"User: {req.query} | Assistant: {result['response']}")

    return result

@app.post("/voice")
async def voice_route(audio: UploadFile = File(...), session_id: str = "default", mode: str = "auto"):
    audio_bytes = await audio.read()
    query_text = transcribe(audio_bytes)

    if not query_text:
        return {"handler": "none", "response": "Didn't catch that.", "transcript": ""}

    context = get_session(session_id)
    recalled = recall_memory(query_text)
    if recalled:
        context = [{"role": "user", "content": f"[recalled context: {' | '.join(recalled)}]"}] + context

    result = await route_query(query_text, context, mode=mode)

    if result["handler"] not in ("error", "cloud_error"):
        append_turn(session_id, "user", query_text)
        append_turn(session_id, "assistant", result["response"])
        store_memory(session_id, f"User: {query_text} | Assistant: {result['response']}")

    result["transcript"] = query_text
    return result

@app.post("/vision")
async def vision_route(source: str = "screen", prompt: str = "Describe what you see and note anything important."):
    image_bytes = capture_screen() if source == "screen" else capture_webcam()
    description = await analyze_image(image_bytes, prompt)
    return {"source": source, "response": description}

@app.post("/agent")
async def agent_route(req: RouteRequest):
    context = get_session(req.session_id)
    result = await run_agent(req.query, context)

    append_turn(req.session_id, "user", req.query)
    append_turn(req.session_id, "assistant", result["response"])
    store_memory(req.session_id, f"User: {req.query} | Assistant: {result['response']}")

    return {"handler": "agent", "response": result["response"], "steps": result["steps"]}

@app.get("/health")
async def health():
    return {"status": "online"}