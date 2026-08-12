"""
Handles two kinds of memory, both pure-Python - no native compilation,
no extra disk space, no C++ build tools required:

1. Short-term: last N turns of the current session (in-memory dict)
2. Long-term: a simple JSON file of past exchanges, recalled by keyword
   overlap - a lightweight substitute for a vector database, chosen
   deliberately to avoid heavy compiled dependencies.
"""
import json
import os
import re
from datetime import datetime

sessions = {}

def get_session(session_id: str):
    return sessions.setdefault(session_id, [])

def append_turn(session_id: str, role: str, content: str):
    sessions[session_id].append({"role": role, "content": content})
    sessions[session_id] = sessions[session_id][-20:]

MEMORY_FILE = "long_term_memory.json"

def _load_memories():
    if not os.path.exists(MEMORY_FILE):
        return []
    with open(MEMORY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def _save_memories(memories):
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(memories, f, indent=2)

def _keywords(text: str) -> set:
    words = re.findall(r"[a-zA-Z0-9]+", text.lower())
    stopwords = {"the", "a", "an", "is", "are", "was", "were", "to", "of", "in",
                 "and", "or", "for", "on", "with", "this", "that", "it", "i", "you"}
    return {w for w in words if w not in stopwords and len(w) > 2}

def store_memory(session_id: str, text: str):
    memories = _load_memories()
    memories.append({
        "session_id": session_id,
        "text": text,
        "timestamp": datetime.utcnow().isoformat()
    })
    memories = memories[-500:]
    _save_memories(memories)

def recall_memory(query: str, n_results: int = 3):
    memories = _load_memories()
    if not memories:
        return []
    query_kw = _keywords(query)
    if not query_kw:
        return []
    scored = []
    for mem in memories:
        mem_kw = _keywords(mem["text"])
        overlap = len(query_kw & mem_kw)
        if overlap > 0:
            scored.append((overlap, mem["text"]))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [text for _, text in scored[:n_results]]
