from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock

from examples.tracking import TASK, TOOLS, demo_model
from runtime import Call, Tool, run


class LoopTests(IsolatedAsyncioTestCase):
    async def test_trace(self):
        model = AsyncMock(side_effect=demo_model)
        result = await run(TASK, model, TOOLS)
        self.assertEqual(result.status, "answered")
        self.assertEqual(result.history[-1]["content"], "运单 SF789 已到杭州分拨中心。")
        self.assertEqual([len(c.args[0]["messages"]) for c in model.await_args_list], [2, 4, 6])
        for i in (2, 4):
            self.assertEqual(result.history[i]["id"], result.history[i+1]["call_id"])

    async def test_changed_data(self):
        tools = {"get_order": Tool("", "order_id", lambda _: "NEW"),
                 "track": Tool("", "tracking_no", {"NEW": "已签收"}.__getitem__)}
        result = await run(TASK, demo_model, tools)
        self.assertEqual(result.history[-1]["content"], "运单 NEW 已签收。")

    async def test_clarification(self):
        result = await run("到哪了？", demo_model, TOOLS)
        self.assertEqual(result.rounds, 1)
        self.assertEqual(result.history[-1]["content"], "请提供订单号。")

    async def test_missing_order(self):
        result = await run("查询 A999", demo_model, TOOLS)
        self.assertEqual((result.status, result.rounds), ("tool_error", 1))

    async def test_rejected_calls(self):
        for call in [Call("delete", {}), Call("track", {}), Call("track", {"tracking_no": 1})]:
            result = await run(TASK, AsyncMock(return_value=call), TOOLS)
            self.assertEqual(result.status, "tool_error")

    async def test_limit(self):
        result = await run(TASK, demo_model, TOOLS, max_rounds=2)
        self.assertEqual(result.status, "round_limit")
        self.assertEqual(result.history[-1]["role"], "tool")

    async def test_empty_response(self):
        result = await run(TASK, AsyncMock(return_value=""), TOOLS)
        self.assertEqual(result.status, "invalid_response")
