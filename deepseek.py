"""DeepSeek Chat Completions adapter. Only non-streaming, one call per turn."""
import asyncio
import http.client
import json
import os
from pathlib import Path
from time import perf_counter

from runtime import Call, Halt

HOST = "api.deepseek.com"
PATH = "/chat/completions"


def config():
    path = Path(__file__).with_name(".env")
    local = dict(line.split("=", 1) for line in path.read_text().splitlines()
                 if "=" in line and not line.startswith("#")) if path.exists() else {}
    key = os.getenv("DEEPSEEK_API_KEY") or local.get("DEEPSEEK_API_KEY")
    if not key:
        raise RuntimeError("Set DEEPSEEK_API_KEY in the environment or .env")
    return key, os.getenv("DEEPSEEK_MODEL") or local.get("DEEPSEEK_MODEL", "deepseek-flash")


def wire_message(m):
    if m["role"] == "tool":
        return {"role": "tool", "tool_call_id": m["call_id"], "content": m["content"]}
    return m.get("provider_message", m)


def payload(context, model):
    tools = []
    for spec in context["tools"]:
        param = spec["required_string"]
        tools.append({"type": "function", "function": {
            "name": spec["name"], "description": spec["description"],
            "parameters": {"type": "object", "properties": {param: {"type": "string"}},
                           "required": [param], "additionalProperties": False},
        }})
    return {"model": model, "messages": [wire_message(m) for m in context["messages"]],
            "tools": tools, "tool_choice": "auto", "thinking": {"type": "enabled"},
            "reasoning_effort": "high", "stream": False, "max_tokens": 2048}


def parse(body):
    try:
        choice = body["choices"][0]
        msg = choice["message"]
        finish = choice["finish_reason"]
        if msg.get("refusal") or finish == "content_filter":
            return Halt("refused")
        if finish == "length":
            return Halt("truncated")
        calls = msg.get("tool_calls") or []
        if finish == "stop" and not calls:
            return msg["content"] if isinstance(msg["content"], str) else Halt("invalid_response")
        if finish != "tool_calls" or not calls:
            return Halt("invalid_response")
        if len(calls) != 1:
            return Halt("multiple_calls_unsupported")
        call = calls[0]
        if call["type"] != "function" or not isinstance(call["id"], str) or not call["id"]:
            return Halt("invalid_response")
        f = call["function"]
        return Call(f["name"], json.loads(f["arguments"]), call["id"], msg)
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        return Halt("invalid_response")


def post(key, data):
    conn = http.client.HTTPSConnection(HOST, timeout=60)
    try:
        conn.request("POST", PATH, json.dumps(data, ensure_ascii=False).encode(),
                     {"Content-Type": "application/json", "Authorization": "Bearer " + key})
        response = conn.getresponse()
        return response.status, json.load(response)
    finally:
        conn.close()


def redact(obj):
    if isinstance(obj, list):
        return [redact(x) for x in obj]
    if isinstance(obj, dict):
        return {k: "[omitted]" if k == "reasoning_content" else redact(v)
                for k, v in obj.items()}
    return obj


class DeepSeek:
    def __init__(self, trace=None):
        self.key, self.model = config()
        self.trace = trace

    async def __call__(self, context):
        data = payload(context, self.model)
        start = perf_counter()
        status, body = await asyncio.to_thread(post, self.key, data)
        if self.trace:
            self.trace(redact({"request": data, "response": body, "http_status": status,
                               "elapsed_ms": round((perf_counter() - start) * 1000)}))
        if status != 200:
            return Halt(f"http_{status}")
        return parse(body)
