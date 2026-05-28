from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from core.database import get_db
from core.agent import chat
from schemas.chat_dto import (
    MessageOut, MessageListOut, MessageQuery,
    SessionOut, SessionListOut, SessionQuery,
    ChatRequest, ChatResponse,
)
from services import chat_service

router = APIRouter(prefix="/chat", tags=["Chat"])


# ========== 对话接口 ==========

@router.post("/completions", response_model=ChatResponse, summary="与 AI 对话")
def chat_completions(req: ChatRequest):
    reply = chat(req.message, req.session_id)
    return ChatResponse(reply=reply, session_id=req.session_id)


# ========== 消息接口 ==========

@router.get("/messages", response_model=MessageListOut, summary="分页查询消息列表")
def list_messages(
    session_id: int | None = Query(default=None, description="会话ID"),
    role: str | None = Query(default=None, description="角色: user/assistant/system"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
):
    params = MessageQuery(session_id=session_id, role=role, page=page, page_size=page_size)
    return chat_service.query_messages(db, params)


@router.get("/messages/{message_id}", response_model=MessageOut, summary="查询单条消息")
def get_message(message_id: int, db: Session = Depends(get_db)):
    msg = chat_service.get_message_detail(db, message_id)
    if not msg:
        raise HTTPException(status_code=404, detail="消息不存在")
    return msg


# ========== 会话接口 ==========

@router.get("/sessions", response_model=SessionListOut, summary="分页查询会话列表")
def list_sessions(
    user_id: int | None = Query(default=None, description="用户ID"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
):
    params = SessionQuery(user_id=user_id, page=page, page_size=page_size)
    return chat_service.query_sessions(db, params)


@router.get("/sessions/{session_id}", response_model=SessionOut, summary="查询单个会话")
def get_session(session_id: int, db: Session = Depends(get_db)):
    s = chat_service.get_session_detail(db, session_id)
    if not s:
        raise HTTPException(status_code=404, detail="会话不存在")
    return s


@router.get("/sessions/{session_id}/history", response_model=list[MessageOut], summary="获取会话聊天记录")
def get_session_history(session_id: int, db: Session = Depends(get_db)):
    return chat_service.get_session_history(db, session_id)
