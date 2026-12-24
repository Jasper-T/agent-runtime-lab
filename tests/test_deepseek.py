import json
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from deepseek import DeepSeek, parse, payload
from examples.tracking import TASK, TOOLS
from runtime import build_context, run


def response(finish, **message):
    return {"choices": [{"finish_reason": finish, "message": {"role": "assistant", **message}}]}


def request_tool(name, identifier, args):
    return response("tool_calls", content=None, reasoning_content="test-only",
                    tool_calls=[{"type": "function", "id": identifier, "function": {
                        "name": name, "arguments": json.dumps(args)}}])


class ProtocolTests(IsolatedAsyncioTestCase):
    @patch("deepseek.config", return_value=("test-key", "deepseek-flash"))
    @patch("deepseek.post")
    async def test_round_trip(self, post, config):
        first = request_tool("get_order", "id1", {"order_id": "A102"})
        second = request_tool("track", "id2", {"tracking_no": "SF789"})
        post.side_effect = [(200, first), (200, second), (200, response("stop", content="已到杭州分拨中心"))]
        trace = []
        result = await run(TASK, DeepSeek(trace.append), TOOLS)
        self.assertEqual(result.status, "answered")
        sent = [call.args[1]["messages"] for call in post.call_args_list]
        self.assertEqual(list(map(len, sent)), [2, 4, 6])
        self.assertEqual(sent[1][-2], first["choices"][0]["message"])
        self.assertEqual(sent[1][-1], {"role": "tool", "tool_call_id": "id1", "content": "SF789"})
        self.assertEqual(sent[2][-1]["tool_call_id"], "id2")
        self.assertEqual(sent[2][-1]["content"], "已到杭州分拨中心")
        self.assertNotIn("test-only", str(trace))
        self.assertNotIn("test-key", str(trace))

    def test_schema(self):
        data = payload(build_context([], TOOLS), "deepseek-flash")
        self.assertEqual(data["tools"][0]["function"]["parameters"]["required"], ["order_id"])
        self.assertNotIn("SF789", json.dumps(data))

    def test_stop_reasons(self):
        self.assertEqual(parse(response("length", content="partial")).status, "truncated")
        self.assertEqual(parse(response("content_filter")).status, "refused")
        self.assertEqual(parse(response("stop", refusal="no")).status, "refused")

    def test_bad_arguments(self):
        data = request_tool("track", "id", {})
        data["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"] = "{"
        self.assertEqual(parse(data).status, "invalid_response")

    def test_parallel(self):
        data = request_tool("track", "id", {})
        data["choices"][0]["message"]["tool_calls"] *= 2
        self.assertEqual(parse(data).status, "multiple_calls_unsupported")

    @patch("deepseek.config", return_value=("test-key", "deepseek-flash"))
    @patch("deepseek.post", return_value=(402, {"error": {"code": "insufficient_balance_error"}}))
    async def test_balance(self, post, config):
        result = await run(TASK, DeepSeek(), TOOLS)
        self.assertEqual(result.status, "http_402")
        post.assert_called_once()
