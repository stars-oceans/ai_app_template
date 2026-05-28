from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# ========== 响应 DTO ==========

class MessageOut(BaseModel):
    """单条消息的响应模型"""
    id: int
    session_id: int
    role: Optional[str] = None
    content: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class SessionOut(BaseModel):
    """会话的响应模型"""
    id: int
    user_id: int
    title: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    thread_id: Optional[str] = None

    model_config = {"from_attributes": True}


class MessageListOut(BaseModel):
    """消息列表响应"""
    total: int = Field(description="总条数")
    items: list[MessageOut] = Field(description="消息列表")


class SessionListOut(BaseModel):
    """会话列表响应"""
    total: int = Field(description="总条数")
    items: list[SessionOut] = Field(description="会话列表")


# ========== 对话 DTO ==========

class ChatRequest(BaseModel):
    """对话请求"""
    message: str = Field(description="用户输入的消息")
    session_id: str = Field(default="default", description="会话ID，相同ID共享上下文记忆")


class ChatResponse(BaseModel):
    """对话响应"""
    reply: str = Field(description="AI 回复内容")
    session_id: str = Field(description="会话ID")


# ========== 请求 DTO ==========

class MessageQuery(BaseModel):
    """查询消息的请求参数"""
    session_id: Optional[int] = Field(default=None, description="按会话ID筛选")
    role: Optional[str] = Field(default=None, description="按角色筛选: user/assistant/system")
    page: int = Field(default=1, ge=1, description="页码")
    page_size: int = Field(default=20, ge=1, le=100, description="每页条数")


class SessionQuery(BaseModel):
    """查询会话的请求参数"""
    user_id: Optional[int] = Field(default=None, description="按用户ID筛选")
    page: int = Field(default=1, ge=1, description="页码")
    page_size: int = Field(default=20, ge=1, le=100, description="每页条数")
