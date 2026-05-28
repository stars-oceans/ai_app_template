# LangChain AI 应用开发指南（Skills）

> 基于项目实战整理，覆盖模型调用、智能体、多模态、工具、记忆、结构化输出等核心能力。
> 运行环境：Python 3.14+ / uv 包管理 / `.env` 管理密钥


技术选型可以使用 
后端：FastAPI
AI：LangChain / LangGraph
数据库：MySQL
缓存：Redis
通信：WebSocket（流式输出）

---

## 目录

1. [环境与依赖](#1-环境与依赖)
2. [模型初始化](#2-模型初始化)
3. [基础调用（invoke / stream）](#3-基础调用)
4. [创建智能体（Agent）](#4-创建智能体)
5. [消息类型](#5-消息类型)
6. [系统提示词（System Prompt）](#6-系统提示词)
7. [结构化输出（response_format）](#7-结构化输出)
8. [工具（Tool）](#8-工具)
9. [预定义第三方工具（TavilySearch）](#9-预定义第三方工具)
10. [多模态（图片 / 语音）](#10-多模态)
11. [短期记忆（Checkpointer）](#11-短期记忆)
12. [记忆持久化（MySQL）](#12-记忆持久化)
13. [记忆管理策略（SummarizationMiddleware）](#13-记忆管理策略)
14. [完整 Agent 搭建模板](#14-完整-agent-搭建模板)

---

## 1. 环境与依赖

### .env 配置

```env
DEEPSEEK_API_KEY=sk-xxx
AL_API_KEY=sk-xxx
AL_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
TAVILY_API_KEY=tvly-xxx
MYSQL_URL=mysql+pymysql://user:password@127.0.0.1:3306/dbname
```

### 核心依赖（pyproject.toml）

```toml
dependencies = [
    "langchain>=1.2.15",
    "langchain-core>=1.3.0",
    "langchain-community>=0.4.1",
    "langchain-deepseek>=1.0.1",
    "langchain-tavily>=0.2.18",
    "langgraph-checkpoint-postgres>=3.1.0",
    "pydantic>=2.13.3",
    "python-dotenv>=1.2.2",
    "pymysql>=1.1.3",
    "sqlalchemy>=2.0.49",
    "cryptography>=46.0.7",
    "dashscope>=1.25.17",
]
```

### 安装

```bash
uv add langchain langchain-core langchain-community langchain-deepseek langchain-tavily
uv add langgraph-checkpoint-postgres pydantic python-dotenv
uv add pymysql sqlalchemy cryptography   # MySQL 持久化需要
uv add dashscope                          # 阿里云语音合成需要
```

---

## 2. 模型初始化

### 方式一：自动识别（推荐）

`init_chat_model` 根据模型名自动匹配 provider，只需在 `.env` 中配好对应的 API Key。

```python
from langchain.chat_models import init_chat_model
model = init_chat_model("deepseek-chat")  # 自动识别 DeepSeek
```

### 方式二：OpenAI 兼容模式（阿里百炼等）

当模型走 OpenAI 兼容接口时，必须指定 `model_provider="openai"` + 自定义 `base_url`。

```python
model = init_chat_model(
    model="qwen-plus",             # 或 qwen3-max、qwen3.5-plus 等
    model_provider="openai",       # 兼容模式必须用这个
    api_key=os.getenv("AL_API_KEY"),
    base_url=os.getenv("AL_BASE_URL"),
)
```

### 方式三：专用 Provider 类

部分模型有独立 SDK 集成（无需走 OpenAI 兼容层）。

```python
from langchain_community.chat_models.tongyi import ChatTongyi
model = ChatTongyi(model="qwen-max", dashscope_api_key=os.getenv("AL_API_KEY"))
```

---

## 3. 基础调用

### 一次性调用（invoke）

```python
response = model.invoke("你好")
print(response.content)
```

### 流式调用（stream）

```python
for chunk in model.stream("你好，介绍一下你自己"):
    print(chunk.content, end="", flush=True)
```

### 传入消息列表

```python
response = model.invoke([
    {"role": "system", "content": "你是小美"},
    {"role": "user",   "content": "你是谁？"},
])
```

---

## 4. 创建智能体

`create_agent` 是 LangChain 创建 Agent 的核心函数，返回一个 LangGraph `CompiledGraph`。

```python
from langchain.agents import create_agent

agent = create_agent(
    model=model,                      # 必填：大模型
    tools=[...],                      # 可选：工具列表
    system_prompt="...",              # 可选：系统提示词
    response_format=MySchema,         # 可选：结构化输出 Schema
    checkpointer=checkpointer,        # 可选：短期记忆
    middleware=[...],                  # 可选：中间件（总结压缩等）
)
```

### 调用方式

```python
# invoke — 一次性返回全部结果
res = agent.invoke({"messages": [HumanMessage(content="...")]})

# stream — 流式输出（stream_mode="messages"）
for chunk, metadata in agent.stream(
    {"messages": [...]},
    stream_mode="messages"
):
    print(chunk.content, end="", flush=True)
```

---

## 5. 消息类型

```python
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
```

| 类型 | 用途 | 示例 |
|------|------|------|
| `SystemMessage` | 系统指令，设定角色/约束 | `SystemMessage(content="你是小美")` |
| `HumanMessage` | 用户输入 | `HumanMessage(content="你好")` |
| `AIMessage` | AI 历史回复（可手动注入） | `AIMessage(content="你好！")` |

**多轮对话示例**：按顺序传入 System -> Human -> AI -> Human -> ...

```python
res = agent.invoke({
    "messages": [
        SystemMessage(content="你是小美"),
        HumanMessage(content="你好"),
        AIMessage(content="你好！我是小美~"),
        HumanMessage(content="你刚刚说了啥？"),
    ],
})
```

---

## 6. 系统提示词

通过 `system_prompt` 参数或直接在 messages 中放 `SystemMessage`，约束 Agent 的角色和行为。

```python
system_prompt = """
## 身份
- 你是一个科幻小说家，根据用户的要求创建一个太空之都。
"""

agent = create_agent(model=model, system_prompt=system_prompt)
```

**最佳实践**：
- 用 Markdown 结构化提示词（标题、列表、示例）
- 明确输出格式要求
- 可嵌入 few-shot 示例指导模型输出

---

## 7. 结构化输出

用 Pydantic `BaseModel` 定义输出 Schema，传入 `response_format`，Agent 会被强制按 Schema 输出。

### 定义 Schema

```python
from pydantic import BaseModel, Field

class Reference(BaseModel):
    title: str = Field(description="引用网页的标题")
    url: str = Field(description="引用网页的链接")

class AnswerInfo(BaseModel):
    answer: str = Field(description="最终回答内容")
    reference: list[Reference] = Field(description="引用的网页列表")
```

### 使用

```python
agent = create_agent(model=model, response_format=AnswerInfo)
res = agent.invoke({"messages": [HumanMessage(content="...")]})

# 取出结构化结果
result: AnswerInfo = res["structured_response"]
print(result.answer)
for ref in result.reference:
    print(f"[{ref.title}]({ref.url})")
```

**要点**：
- 结果在 `res["structured_response"]` 中
- `Field(description=...)` 帮助模型理解字段含义
- 结构化输出与记忆、工具等功能正交，可同时使用
- 结构化输出时不能用 `stream_mode="messages"`，需用 `invoke`

---

## 8. 工具

### 自定义工具（@tool 装饰器）

```python
from langchain_core.tools import tool

@tool
def get_weather(city: str) -> str:
    """获取指定城市的天气信息"""        # docstring 是工具描述，模型据此决定是否调用
    return f"{city} 的天气是晴天，温度是 25 度。"

@tool
def zhifu(mey):
    """模拟支付工具"""
    return f"支付成功！"
```

### 注册到 Agent

```python
agent = create_agent(model=model, tools=[get_weather, zhifu])
```

**要点**：
- `@tool` 装饰器将函数转为 LangChain Tool
- **docstring 必须写**：模型根据描述判断何时调用工具
- 参数类型注解帮助模型正确传参
- 可注册多个工具，Agent 自动决定调用哪个

---

## 9. 预定义第三方工具

以 TavilySearch（联网搜索）为例：

```python
from langchain_tavily import TavilySearch

web_search = TavilySearch(max_results=5, topic="general")

agent = create_agent(
    model=model,
    tools=[web_search],
    system_prompt="回答时必须给出引用来源。",
    response_format=AnswerInfo,
)
```

**工作流程**：
1. 模型读取用户问题
2. 判断需要联网搜索 -> 调用 TavilySearch
3. 工具返回搜索结果（标题、URL、摘要）
4. 模型基于搜索结果按 Schema 生成最终回答

**环境变量**：需在 `.env` 中配置 `TAVILY_API_KEY`

---

## 10. 多模态

### 图片（URL）

```python
HumanMessage([
    {"type": "text",  "text": "请描述图中内容"},
    {"type": "image", "url": "https://example.com/photo.jpg"},
])
```

### 图片（本地 Base64）

```python
import base64

def image_to_base64(image_path):
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")

img_b64 = image_to_base64("photo.png")

HumanMessage([
    {"type": "text",  "text": "请描述图中内容"},
    {"type": "image", "url": f"data:image/jpeg;base64,{img_b64}"},
])
```

### 语音合成（阿里云 TTS）

```python
import dashscope, base64

dashscope.api_key = "sk-xxx"

response = dashscope.audio.qwen_tts.SpeechSynthesizer.call(
    model="qwen3-tts-flash",
    text="要转语音的文本",
    voice="Cherry",
)

if response.status_code == 200:
    audio_data = base64.b64decode(response.output["audio"])
    with open("output.mp3", "wb") as f:
        f.write(audio_data)
```

**注意**：
- 多模态需要模型本身支持（如 qwen3.5-plus），DeepSeek 纯文本模型不支持图片
- 语音合成走 dashscope SDK，不经过 LangChain

---

## 11. 短期记忆

### 核心概念

- **Checkpointer**：LangGraph 在每步执行后自动"存档"完整 messages 历史
- **thread_id**：标识一条对话线程，同 thread_id 共享记忆，不同 thread_id 隔离

### InMemorySaver（内存存储）

```python
from langgraph.checkpoint.memory import InMemorySaver

checkpointer = InMemorySaver()

agent = create_agent(
    model=model,
    tools=[web_search],
    checkpointer=checkpointer,       # 传入即拥有短期记忆
)
```

### 调用时指定 thread_id

```python
response = agent.invoke(
    {"messages": [HumanMessage(content="用户输入")]},
    {"configurable": {"thread_id": "user-001"}},  # 同 thread_id 共享记忆
)
```

**特点**：
- 每次 invoke 只需传"本轮"新消息，LangGraph 自动拼接历史
- `InMemorySaver` 进程结束即丢失，适合 Demo / 开发
- 生产环境用 `SqliteSaver` / `PostgresSaver` 做持久化

---

## 12. 记忆持久化

### 方案：SQLChatMessageHistory + MySQL

当 LangGraph 没有对应数据库的 Saver 时（如 MySQL），可用 `SQLChatMessageHistory` 手动管理历史。

```python
from langchain_community.chat_message_histories import SQLChatMessageHistory

MYSQL_URL = os.getenv("MYSQL_URL")  # mysql+pymysql://user:pwd@host:3306/db

def get_history(session_id: str) -> SQLChatMessageHistory:
    return SQLChatMessageHistory(
        session_id=session_id,
        connection=MYSQL_URL,
        table_name="message_store",   # 自动建表
    )

def chat(user_input: str, session_id: str = "user-001"):
    history = get_history(session_id)

    # 1. 历史 + 本轮消息一起喂给 Agent
    user_msg = HumanMessage(content=user_input)
    messages = list(history.messages) + [user_msg]
    response = agent.invoke({"messages": messages})

    # 2. 写回 MySQL
    history.add_user_message(user_input)
    result = response["structured_response"]
    history.add_ai_message(result.answer)
    return result
```

**SQLChatMessageHistory API**：
- `.messages` -- 读出全部历史（`list[BaseMessage]`）
- `.add_user_message(text)` -- 追加 HumanMessage
- `.add_ai_message(text)` -- 追加 AIMessage
- `.clear()` -- 清空该 session 历史

**依赖**：`pymysql` + `sqlalchemy` + `cryptography` + `langchain-community`

---

## 13. 记忆管理策略

### SummarizationMiddleware（会话总结压缩）

当对话变长时，自动将旧消息压缩为摘要，避免上下文窗口溢出。

```python
from langchain.agents.middleware import SummarizationMiddleware

summarization = SummarizationMiddleware(
    model="deepseek-chat",          # 用于生成摘要的模型
    trigger=("messages", 6),        # 消息数 >= 6 时触发
    keep=("messages", 2),           # 压缩后保留最近 2 条
)

agent = create_agent(
    model=model,
    tools=[web_search],
    checkpointer=checkpointer,      # 必须有 checkpointer
    middleware=[summarization],     # 挂载中间件
)
```

### trigger 触发条件

| 类型 | 示例 | 含义 |
|------|------|------|
| `("messages", N)` | `("messages", 6)` | 消息数 >= N 时触发 |
| `("tokens", N)` | `("tokens", 4000)` | token 数 >= N 时触发 |
| `("fraction", F)` | `("fraction", 0.8)` | 占模型上下文窗口 80% 时触发 |

可传列表实现 OR 逻辑：`trigger=[("tokens", 3000), ("messages", 6)]`

### keep 保留策略

与 trigger 格式相同，指定压缩后保留多少最近内容。

### 查看记忆状态

```python
state = agent.get_state({"configurable": {"thread_id": "user-001"}})
messages = state.values.get("messages", [])
for msg in messages:
    print(f"{msg.__class__.__name__}: {msg.content[:100]}")
```

压缩后，旧消息会被替换为一条包含摘要的 `HumanMessage`（以 "Here is a summary..." 开头）。

---

## 14. 完整 Agent 搭建模板

一个生产级 Agent 通常包含以下组件，按需组合：

```python
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
from langchain.agents.middleware import SummarizationMiddleware
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langchain_tavily import TavilySearch
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import BaseModel, Field

load_dotenv()

# ========== 1. 模型 ==========
model = init_chat_model("deepseek-chat")

# ========== 2. 工具 ==========
web_search = TavilySearch(max_results=5, topic="general")

@tool
def my_custom_tool(param: str) -> str:
    """自定义工具描述（模型据此判断何时调用）"""
    return f"处理结果: {param}"

# ========== 3. 结构化输出 ==========
class MyOutput(BaseModel):
    answer: str = Field(description="回答内容")
    confidence: float = Field(description="置信度 0-1")

# ========== 4. 记忆 ==========
checkpointer = InMemorySaver()

# ========== 5. 中间件 ==========
summarization = SummarizationMiddleware(
    model="deepseek-chat",
    trigger=("messages", 10),
    keep=("messages", 4),
)

# ========== 6. 组装 Agent ==========
agent = create_agent(
    model=model,
    tools=[web_search, my_custom_tool],
    system_prompt="你是一个智能助手。",
    response_format=MyOutput,
    checkpointer=checkpointer,
    middleware=[summarization],
)

# ========== 7. 调用 ==========
def chat(user_input: str, thread_id: str = "default"):
    response = agent.invoke(
        {"messages": [HumanMessage(content=user_input)]},
        {"configurable": {"thread_id": thread_id}},
    )
    return response["structured_response"]
```

---

## 速查表

| 需求 | 关键代码 |
|------|----------|
| 初始化模型 | `init_chat_model("deepseek-chat")` |
| OpenAI 兼容 | `init_chat_model(model=..., model_provider="openai", api_key=..., base_url=...)` |
| 创建 Agent | `create_agent(model=model, tools=[...])` |
| 自定义工具 | `@tool` 装饰器 + docstring |
| 第三方工具 | `TavilySearch(max_results=5)` |
| 结构化输出 | `response_format=MySchema` -> `res["structured_response"]` |
| 系统提示词 | `system_prompt="..."` 或 `SystemMessage(content="...")` |
| 流式输出 | `agent.stream({...}, stream_mode="messages")` |
| 短期记忆 | `checkpointer=InMemorySaver()` + `thread_id` |
| MySQL 记忆 | `SQLChatMessageHistory(session_id=..., connection=MYSQL_URL)` |
| 会话压缩 | `middleware=[SummarizationMiddleware(trigger=..., keep=...)]` |
| 多模态图片 | `HumanMessage([{"type":"text",...}, {"type":"image","url":...}])` |
| 语音合成 | `dashscope.audio.qwen_tts.SpeechSynthesizer.call(...)` |
| 查看记忆 | `agent.get_state({"configurable": {"thread_id": ...}})` |
