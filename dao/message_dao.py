from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from models.message import ChatMessage, ChatSession


# ========== ChatMessage DAO ==========

def get_message_by_id(db: Session, message_id: int) -> Optional[ChatMessage]:
    """根据 ID 查询单条消息"""
    return db.query(ChatMessage).filter(ChatMessage.id == message_id).first()


def get_messages(
    db: Session,
    session_id: Optional[int] = None,
    role: Optional[str] = None,
    offset: int = 0,
    limit: int = 20,
) -> list[ChatMessage]:
    """分页查询消息列表"""
    query = db.query(ChatMessage)
    if session_id is not None:
        query = query.filter(ChatMessage.session_id == session_id)
    if role:
        query = query.filter(ChatMessage.role == role)
    return query.order_by(ChatMessage.created_at.desc()).offset(offset).limit(limit).all()


def count_messages(
    db: Session,
    session_id: Optional[int] = None,
    role: Optional[str] = None,
) -> int:
    """统计消息总数"""
    query = db.query(func.count(ChatMessage.id))
    if session_id is not None:
        query = query.filter(ChatMessage.session_id == session_id)
    if role:
        query = query.filter(ChatMessage.role == role)
    return query.scalar()


def get_messages_by_session(db: Session, session_id: int) -> list[ChatMessage]:
    """获取某个会话的全部消息（按时间正序）"""
    return (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )


# ========== ChatSession DAO ==========

def get_session_by_id(db: Session, session_id: int) -> Optional[ChatSession]:
    """根据 ID 查询单个会话"""
    return db.query(ChatSession).filter(ChatSession.id == session_id).first()


def get_sessions(
    db: Session,
    user_id: Optional[int] = None,
    offset: int = 0,
    limit: int = 20,
) -> list[ChatSession]:
    """分页查询会话列表"""
    query = db.query(ChatSession)
    if user_id is not None:
        query = query.filter(ChatSession.user_id == user_id)
    return query.order_by(ChatSession.updated_at.desc()).offset(offset).limit(limit).all()


def count_sessions(
    db: Session,
    user_id: Optional[int] = None,
) -> int:
    """统计会话总数"""
    query = db.query(func.count(ChatSession.id))
    if user_id is not None:
        query = query.filter(ChatSession.user_id == user_id)
    return query.scalar()
