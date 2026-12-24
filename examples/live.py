"""Run only the built-in fictional tasks. Each invocation consumes API credits."""
import argparse
import asyncio
import json

from deepseek import DeepSeek
from examples.tracking import TASK, TOOLS
from runtime import run

TASKS = {"order": TASK, "missing": "帮我查一下订单 A999 到哪了？",
         "clarify": "帮我查一下物流，我还没提供订单号，请先问我要什么信息。"}


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("case", choices=TASKS, default="order", nargs="?")
    args = parser.parse_args()
    trace = []
    result = await run(TASKS[args.case], DeepSeek(trace.append), TOOLS)
    print(json.dumps({"case": args.case, "rounds": trace, "status": result.status,
                      "last": result.history[-1]}, ensure_ascii=False, indent=2))
    if result.status.startswith("http_"):
        raise SystemExit(result.status)


if __name__ == "__main__":
    asyncio.run(main())
