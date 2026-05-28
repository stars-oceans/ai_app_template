from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
from langchain_community.chat_message_histories import SQLChatMessageHistory
from langchain_core.messages import HumanMessage

from core.config import AL_API_KEY, AL_BASE_URL, MODEL_NAME, MYSQL_URL

# 初始化大模型（OpenAI 兼容模式，接阿里百炼）
model = init_chat_model(
    model=MODEL_NAME,
    model_provider="openai",
    api_key=AL_API_KEY,
    base_url=AL_BASE_URL,
)

# 创建 Agent
agent = create_agent(
    model=model,
    system_prompt="你是一个智能助手，请用简洁专业的方式回答用户问题。",
)


def get_history(session_id: str) -> SQLChatMessageHistory:
    """获取某个会话的 MySQL 历史记录"""
    return SQLChatMessageHistory(
        session_id=session_id,
        connection=MYSQL_URL,
        table_name="message_store",
    )


def chat(user_input: str, session_id: str = "default") -> str:
    """与 Agent 对话，自动读写 MySQL 历史"""
    history = get_history(session_id)

    # 历史消息 + 本轮新消息
    user_msg = HumanMessage(content=user_input)
    messages = list(history.messages) + [user_msg]

    # 调用 Agent
    response = agent.invoke({"messages": messages})

    # 提取回复内容
    ai_content = response["messages"][-1].content

    # 写回 MySQL
    history.add_user_message(user_input)
    history.add_ai_message(ai_content)

    return ai_content
