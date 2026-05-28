from sqlalchemy.orm import Session

from dao import message_dao
from schemas.chat_dto import (
    MessageQuery, MessageOut, MessageListOut,
    SessionQuery, SessionOut, SessionListOut,
)


# ========== Message Service ==========

def get_message_detail(db: Session, message_id: int) -> MessageOut | None:
    """查询单条消息详情"""
    msg = message_dao.get_message_by_id(db, message_id)
    if not msg:
        return None
    return MessageOut.model_validate(msg)


def query_messages(db: Session, params: MessageQuery) -> MessageListOut:
    """分页查询消息列表"""
    offset = (params.page - 1) * params.page_size

    total = message_dao.count_messages(db, params.session_id, params.role)
    items = message_dao.get_messages(
        db,
        session_id=params.session_id,
        role=params.role,
        offset=offset,
        limit=params.page_size,
    )

    return MessageListOut(
        total=total,
        items=[MessageOut.model_validate(m) for m in items],
    )


def get_session_history(db: Session, session_id: int) -> list[MessageOut]:
    """获取某个会话的完整聊天记录"""
    messages = message_dao.get_messages_by_session(db, session_id)
    return [MessageOut.model_validate(m) for m in messages]


# ========== Session Service ==========

def get_session_detail(db: Session, session_id: int) -> SessionOut | None:
    """查询单个会话详情"""
    s = message_dao.get_session_by_id(db, session_id)
    if not s:
        return None
    return SessionOut.model_validate(s)


def query_sessions(db: Session, params: SessionQuery) -> SessionListOut:
    """分页查询会话列表"""
    offset = (params.page - 1) * params.page_size

    total = message_dao.count_sessions(db, params.user_id)
    items = message_dao.get_sessions(
        db,
        user_id=params.user_id,
        offset=offset,
        limit=params.page_size,
    )

    return SessionListOut(
        total=total,
        items=[SessionOut.model_validate(s) for s in items],
    )
