"""A deterministic stand-in for a model. All order data is fictional."""
import asyncio
import json
import re

from runtime import Call, Tool, run

TASK = "帮我查一下订单 A102 到哪了？"
TOOLS = {
    "get_order": Tool("按订单号查询运单号", "order_id", {"A102": "SF789"}.__getitem__),
    "track": Tool("按运单号查询物流状态", "tracking_no", {"SF789": "已到杭州分拨中心"}.__getitem__),
}


async def demo_model(context):
    messages = context["messages"]
    last = messages[-1]
    if last["role"] == "user":
        order = re.search(r"A[0-9]+", last["content"])
        if not order:
            return "请提供订单号。"
        return Call("get_order", {"order_id": order.group()})
    if messages[-2]["name"] == "get_order":
        return Call("track", {"tracking_no": last["content"]})
    return f"运单 {messages[-2]['arguments']['tracking_no']} {last['content']}。"


async def main():
    async def traced_model(context):
        print("本轮输入", json.dumps(context, ensure_ascii=False, indent=2))
        action = await demo_model(context)
        print("模拟模型输出", action)
        return action

    result = await run(TASK, traced_model, TOOLS)
    print(result.status, result.rounds, result.history[-1])


if __name__ == "__main__":
    asyncio.run(main())
