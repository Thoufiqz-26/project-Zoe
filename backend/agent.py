"""
Agent loop, fully local via Ollama's tool-calling support. Sends the
query + tool schemas, executes any tool calls the model requests, feeds
results back, repeats until the model returns a final plain-text answer
(max 5 steps to avoid runaway loops).
"""
import os
import json
import httpx
from tools import TOOLS, TOOL_SCHEMAS

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:8b")

async def run_agent(query: str, context: list, max_steps: int = 5) -> dict:
    messages = context + [{"role": "user", "content": query}]
    steps_log = []

    async with httpx.AsyncClient(timeout=180.0) as client:
        for _ in range(max_steps):
            resp = await client.post(
                f"{OLLAMA_HOST}/api/chat",
                json={"model": OLLAMA_MODEL, "messages": messages, "tools": TOOL_SCHEMAS, "stream": False}
            )
            resp.raise_for_status()
            data = resp.json()
            msg = data.get("message", {})
            tool_calls = msg.get("tool_calls")

            if not tool_calls:
                return {"response": msg.get("content", ""), "steps": steps_log}

            messages.append(msg)
            for call in tool_calls:
                fn_name = call["function"]["name"]
                fn_args = call["function"].get("arguments", {})
                if isinstance(fn_args, str):
                    try:
                        fn_args = json.loads(fn_args)
                    except json.JSONDecodeError:
                        fn_args = {}
                fn = TOOLS.get(fn_name)
                result = fn(**fn_args) if fn else f"Unknown tool: {fn_name}"
                steps_log.append(f"{fn_name}({fn_args}) -> {str(result)[:120]}")
                messages.append({"role": "tool", "content": str(result)})

    return {"response": "Reached max steps without a final answer.", "steps": steps_log}
