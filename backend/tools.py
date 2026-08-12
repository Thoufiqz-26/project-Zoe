"""
Defines the tools the agent can call, and executes them. Keep tools
narrow and safe - each one does exactly one thing, no shell access.
"""
import os
import subprocess
from datetime import datetime

def read_file(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()[:3000]
    except Exception as e:
        return f"Error reading file: {e}"

def write_file(path: str, content: str) -> str:
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Wrote {len(content)} chars to {path}"
    except Exception as e:
        return f"Error writing file: {e}"

def list_dir(path: str = ".") -> str:
    try:
        return "\n".join(os.listdir(path))
    except Exception as e:
        return f"Error listing directory: {e}"

def open_app(app_name: str) -> str:
    try:
        subprocess.Popen(["start", "", app_name], shell=True)
        return f"Launched {app_name}"
    except Exception as e:
        return f"Error launching app: {e}"

def get_time(_: str = "") -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

TOOLS = {
    "read_file": read_file,
    "write_file": write_file,
    "list_dir": list_dir,
    "open_app": open_app,
    "get_time": get_time,
}

TOOL_SCHEMAS = [
    {"type": "function", "function": {
        "name": "read_file", "description": "Read a text file's contents",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}
    }},
    {"type": "function", "function": {
        "name": "write_file", "description": "Write content to a file",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}
    }},
    {"type": "function", "function": {
        "name": "list_dir", "description": "List files in a directory",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": []}
    }},
    {"type": "function", "function": {
        "name": "open_app", "description": "Launch a desktop application by name",
        "parameters": {"type": "object", "properties": {"app_name": {"type": "string"}}, "required": ["app_name"]}
    }},
    {"type": "function", "function": {
        "name": "get_time", "description": "Get the current date and time",
        "parameters": {"type": "object", "properties": {}, "required": []}
    }},
]
