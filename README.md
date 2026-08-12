# ZOE

A local-first AI assistant for a BTech final year project. Ollama runs the main brain,
NVIDIA's free NIM API is the cloud fallback, switchable manually via the HUD. Includes
a holographic web interface, voice input/output, screen vision, and an agentic
tool-calling loop.

No ChromaDB, no C++ build tools, no Anthropic/Gemini key required. This build includes
every fix made during development: correct `.env` load order, a thread-safe cloud call
that can't freeze the server, pure-Python memory (no native compilation), and readable
code-block rendering in the activity log.

## Project structure

```
zoe/
├── backend/
│   ├── main.py           # FastAPI app, all routes
│   ├── router.py         # local/cloud/auto mode switch (thread-safe cloud calls)
│   ├── memory.py         # session memory + simple JSON-based recall
│   ├── voice.py          # Whisper speech-to-text
│   ├── vision.py         # Screen/webcam capture + local Ollama vision model
│   ├── tools.py          # Agent tool definitions
│   ├── agent.py          # Agent tool-calling loop (via Ollama)
│   ├── requirements.txt
│   └── .env.example      # Copy to .env and fill in values
└── frontend/
    └── index.html        # The HUD — filled center stage, mode switch, code formatting
```

## Setup — follow in order

### 1. Ollama
Install from https://ollama.com if you haven't. Then pull the models:
```bash
ollama pull qwen3:8b       # main reasoning + agent tool-calling
ollama pull llava          # vision (only needed for "Analyze screen")
```
Check it's running:
```bash
curl http://localhost:11434
```
If that fails, run `ollama serve` in its own terminal and leave it open. If it says
`bind: address already in use`, it's already running — ignore and move on.

### 2. Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install setuptools wheel
pip install -r requirements.txt
copy .env.example .env
```
Open `.env` and add your NVIDIA API key (free, from https://build.nvidia.com):
```
NVIDIA_API_KEY=nvapi-your_actual_key
```
Run the server:
```bash
uvicorn main:app --reload --port 8000
```
Check `http://localhost:8000/health` — should show `{"status": "online"}`.

### 3. Frontend
```bash
cd frontend
python -m http.server 5500
```
Visit `http://localhost:5500`. (Must be `http://localhost`, not `file://` — browsers
block microphone access on `file://`.)

## How to use it

- **Type + Enter** — sends a text query
- **Hold SPACE** — records voice, releases to send
- **Analyze screen button** — captures your screen and describes it (needs `llava`)
- **Auto / Local / Cloud buttons** — pick which brain answers:
  - **Local** — always uses Ollama on your machine (most reliable for live demos)
  - **Cloud** — always uses the NVIDIA-hosted model (free tier, can be slower/less
    consistent — good to have working and documented, but keep Local as your primary
    for a live presentation)
  - **Auto** — picks based on query length/complexity

## Test sequence

| Test | How | Expected |
|---|---|---|
| Local text | Click "Local", type "hi" | Response from Ollama |
| Cloud text | Click "Cloud", type "hi" | Response from NVIDIA (may take longer on first request) |
| Voice | Hold spacebar, speak, release | Transcript shown, response spoken |
| Vision | Click "Analyze screen" | Screenshot captured, described |
| Agent | `curl -X POST http://localhost:8000/agent -H "Content-Type: application/json" -d "{\"query\":\"what time is it\"}"` | Tool call logged, final answer returned |

## Common issues

- **`ModuleNotFoundError: pkg_resources` installing openai-whisper** — run
  `pip install setuptools wheel` first, then retry `pip install -r requirements.txt`.
- **Ollama connection refused** — check `curl http://localhost:11434`. If down, run
  `ollama serve` in its own terminal.
- **Cloud mode times out** — free-tier APIs vary in response time; the server is built
  to survive this gracefully (75s hard timeout, runs in a background thread so it can't
  freeze the rest of the app). If it happens often, just use Local mode.
- **`'uvicorn' is not recognized`** — your venv isn't active, or was created in a
  different folder location. If you moved the project folder after creating the venv,
  delete `venv` and recreate it fresh at the new path.
- **Mic permission blocked** — must be served over `http://localhost`, not `file://`.
- **Vision endpoint fails** — needs `ollama pull llava` separately from the main model.
- **`KEY LOADED: MISSING` in terminal** — `.env` doesn't have `NVIDIA_API_KEY` set, or
  `load_dotenv()` in `main.py` isn't running before the `router` import (it must — check
  the top of `main.py`).

## Suggested report structure

1. Introduction & problem statement
2. Literature survey (existing assistants and their gaps)
3. System architecture
4. Module-wise design: orchestrator, memory, voice, vision, agent
5. Local/cloud mode-switching design, including the thread-safety fix (genuinely good
   engineering content — explain why a blocking call in an async route is dangerous)
6. Implementation details with code snippets
7. Testing (latency, transcription accuracy, tool-call success rate)
8. Results & screenshots
9. Limitations & future scope
10. Conclusion
