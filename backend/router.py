"""
Routing with an explicit mode switch: "local", "cloud", or "auto".

- local: always uses Ollama (free, private, runs on your machine)
- cloud: always uses the NVIDIA-hosted model (free tier, OpenAI-compatible API)
- auto:  uses simple keyword/length heuristics to decide

The cloud call runs in a background thread with a hard asyncio timeout
wrapped around it - this is deliberate: without it, a hung/slow cloud
request would freeze the entire server (including local requests from
other sessions), since FastAPI runs on a single-threaded event loop and
a blocking synchronous call inside it blocks everything.
"""
import os
import asyncio
import httpx
from openai import OpenAI

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:8b")
NVIDIA_MODEL = os.getenv("NVIDIA_MODEL", "meta/llama-3.2-3b-instruct")

nvidia_client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=os.getenv("NVIDIA_API_KEY", "")
)

COMPLEX_SIGNALS = [
    "write code", "debug", "explain in detail", "analyze", "research",
    "compare", "essay", "summarize this document", "plan a", "design a"
]

def needs_cloud(query: str) -> bool:
    q = query.lower()
    if len(q.split()) > 60:
        return True
    return any(sig in q for sig in COMPLEX_SIGNALS)

async def call_ollama(query: str, context: list) -> str:
    messages = context + [{"role": "user", "content": query}]
    async with httpx.AsyncClient(timeout=180.0) as client:
        resp = await client.post(
            f"{OLLAMA_HOST}/api/chat",
            json={"model": OLLAMA_MODEL, "messages": messages, "stream": False}
        )
        resp.raise_for_status()
        return resp.json()["message"]["content"]

def _call_cloud_sync(query: str, context: list) -> str:
    messages = context + [{"role": "user", "content": query}]
    resp = nvidia_client.chat.completions.create(
        model=NVIDIA_MODEL,
        messages=messages,
        max_tokens=250,
        timeout=120.0
    )
    return resp.choices[0].message.content

async def call_cloud(query: str, context: list) -> str:
    return await asyncio.wait_for(
        asyncio.to_thread(_call_cloud_sync, query, context),
        timeout=75.0
    )

async def route_query(query: str, context: list, mode: str = "auto") -> dict:
    """
    mode: "local" forces Ollama, "cloud" forces the NVIDIA API,
    "auto" decides based on query complexity.
    """
    use_cloud = (mode == "cloud") or (mode == "auto" and needs_cloud(query))

    if use_cloud:
        try:
            answer = await call_cloud(query, context)
            return {"handler": "cloud", "response": answer}
        except asyncio.TimeoutError:
            return {"handler": "cloud_error", "response": "Cloud call timed out after 75s - the free-tier endpoint may be overloaded. Try again or switch to Local mode."}
        except Exception as e:
            return {"handler": "cloud_error", "response": f"Cloud call failed: {type(e).__name__}: {e}"}
    else:
        try:
            answer = await call_ollama(query, context)
            return {"handler": "local", "response": answer}
        except httpx.ConnectError:
            return {"handler": "error", "response": "Can't reach Ollama - is it running? Check with: curl http://localhost:11434"}
        except httpx.TimeoutException:
            return {"handler": "error", "response": "Local model timed out after 180s - it may be overloaded or your machine is too slow for this model. Try a smaller model, or switch to Cloud mode."}
        except Exception as e:
            return {"handler": "error", "response": f"Local model call failed: {type(e).__name__}: {e}"}
