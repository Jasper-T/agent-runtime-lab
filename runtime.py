"""Minimal, provider-independent loop for read-only, single-argument tools."""
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Tool:
    description: str
    parameter: str
    lookup: Callable[[str], str]


@dataclass(frozen=True)
class Call:
    name: str
    arguments: dict[str, str]
    call_id: str | None = None
    provider_message: dict | None = None


@dataclass(frozen=True)
class Halt:
    status: str


@dataclass
class Result:
    status: str
    history: list[dict]
    rounds: int


def build_context(history, tools):
    return {
        "messages": list(history),
        "tools": [
            {"name": name, "description": tool.description,
             "required_string": tool.parameter}
            for name, tool in tools.items()
        ],
    }


def execute(call, tools):
    tool = tools.get(call.name)
    if tool is None:
        raise ValueError("unknown tool")
    args = call.arguments
    if not isinstance(args, dict) or set(args) != {tool.parameter}:
        raise ValueError("wrong arguments")
    value = args[tool.parameter]
    if not isinstance(value, str) or not value.strip():
        raise ValueError("expected nonempty string")
    return tool.lookup(value)


async def run(task, model, tools, max_rounds=4):
    history = [
        {"role": "system", "content": "只依据查询结果回答物流问题。"},
        {"role": "user", "content": task},
    ]
    for turn in range(1, max_rounds + 1):
        context = build_context(history, tools)
        action = await model(context)
        if isinstance(action, Halt):
            return Result(action.status, history, turn)
        if isinstance(action, str) and action.strip():
            history.append({"role": "assistant", "content": action})
            return Result("answered", history, turn)
        if not isinstance(action, Call) or not isinstance(action.name, str):
            return Result("invalid_response", history, turn)

        call_id = action.call_id or f"c{turn}"
        history.append({"role": "assistant", "id": call_id,
                        "name": action.name, "arguments": action.arguments})
        if action.provider_message is not None:
            history[-1]["provider_message"] = action.provider_message
        try:
            output = execute(action, tools)
        except (KeyError, ValueError) as exc:
            history.append({"role": "tool", "call_id": call_id, "error": str(exc)})
            return Result("tool_error", history, turn)
        history.append({"role": "tool", "call_id": call_id, "content": output})

    return Result("round_limit", history, max_rounds)
