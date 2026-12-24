# 02 · 用 HTTP 观察一次订单查询

[实测 HTTP 402](traces/http-402.json) 和 [模拟的三轮成功路径](traces/simulated.json) 各自记录了完整的 JSON 消息结构。实测时账号余额不足，未产生模型输出。模拟响应使用测试数据，省略用量和服务端元数据。两份记录均不含请求密钥。

## 一次 HTTP 请求的边界

```http
POST /chat/completions HTTP/1.1
Host: api.deepseek.com
Authorization: Bearer <本地密钥>
Content-Type: application/json
```

[post](../deepseek.py) 使用 HTTPS 发送 UTF-8 编码的 JSON，stream=false 时等到完整响应再解析。每轮都发一次 POST。HTTP 200 仅表示请求成功，接下来还要检查 choices[0].finish_reason。HTTP 402 在生成前就停止，不能从 error 取出模型动作。

用户的基础配置保持为 deepseek-flash、thinking.type=enabled、reasoning_effort=high。示例增加 tools、tool_choice=auto 和 max_tokens=2048。auto 允许直接回答或请求工具，2048 限制每次生成，Runner 的 max_rounds=4 限制模型调用次数。两个限制独立。

## 第一轮 · 从订单号拿到运单号

阅读模拟文件 rounds[0].request。messages 只有系统指令和订单问题。tools 是函数声明数组。function.name 用来路由，description 说明何时使用，parameters 是参数的 JSON Schema。get_order 必须收到一个字符串 order_id，不能包含额外字段。函数代码和字典留在本地。

查看 rounds[0].response.choices[0]。finish_reason 为 tool_calls 时，message.tool_calls[0].function.arguments 是一段 JSON **字符串**。解析外层 HTTP JSON 后还要用 json.loads 解析这段字符串，得到字典。运行时校验名称和参数，再执行 get_order。模型提出请求，Python 查询得到 SF789。

## 第二轮 · 把结果发回模型

rounds[1].request.messages 比上轮多两条。先放回模型的完整 assistant 消息，保留工具调用 id、原始 arguments 和思考模式要求的 reasoning_content。再追加本地生成的工具结果。

```json
{"role":"tool","tool_call_id":"id1","content":"SF789"}
```

id1 指向调用请求，SF789 是工具产生的数据。两者不可交换。第二轮模拟响应请求 track，参数是 tracking_no，值来自上面的 content。Python 查询得到“已到杭州分拨中心”。记录中的 [omitted] 只用于展示，不能替代实际回传值。

## 第三轮 · 生成回答

rounds[2].request.messages 共六条。第 5 条为第二个工具请求，第 6 条为关联 id2 的查询结果。第三次响应的 finish_reason 为 stop，message.content 包含最终答复。Runner 返回 answered。若限制为两轮，最后一个工具结果已经存在，但尚未交给模型汇总。

## 对照验证

- order 预期先查 A102，再查 SF789。核对实际回答是否包含正确地点。
- missing 查询 A999。本地字典没有该订单，当前 Runner 返回 tool_error 并停止，不会让模型编造物流。
- clarify 没有订单号，预期模型直接询问必要信息。模型决策有随机性，应核对实际 tool_calls。
- length 代表输出截断，content_filter 映射为 refused。每轮只支持一次调用，多个调用会显式停止，避免部分执行。
- 成功请求可按轮查看 usage.prompt_tokens、completion_tokens、total_tokens 和 elapsed_ms。耗时包含网络往返。HTTP 错误或模拟记录不能用来估算真实生成用量。

## 参考

[DeepSeek Chat Completions](https://api-docs.deepseek.com/zh-cn/api/create-chat-completion/) · [工具调用](https://api-docs.deepseek.com/zh-cn/guides/tool_calls/) · [思考模式](https://api-docs.deepseek.com/zh-cn/guides/thinking_mode/) · [错误码](https://api-docs.deepseek.com/zh-cn/quick_start/error_codes/)
