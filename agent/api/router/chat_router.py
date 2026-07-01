"""Chat API 路由 —— 阶段 6.3/6.4 实现。

端点：
- POST /api/chat              发送消息
- GET  /api/chat/history       对话历史
- GET  /api/chat/state         当前状态
- POST /api/chat/sessions      创建新会话
- GET  /api/chat/sessions/current  当前会话信息
"""

from __future__ import annotations

from fastapi import APIRouter

from agent.api.dependencies import DialogueServiceDep
from agent.api.schemas import ChatBotMessage, ChatObject, ChatRequest, ChatResponse
from agent.domain.messages import BotMessage, FocusedObject, MessageType, UserMessage

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest, service: DialogueServiceDep) -> ChatResponse:
    user_message = _build_user_message(request)
    result = await service.hand_dialogue(user_message)
    return _build_chat_response(result)


@router.get("/history")
async def chat_history(sender_id: str, service: DialogueServiceDep) -> dict:
    messages = await service.load_chat_history(sender_id)
    return {"sender_id": sender_id, "messages": [m.to_dict() for m in messages]}


@router.get("/state")
async def chat_state(sender_id: str, service: DialogueServiceDep) -> dict:
    return await service.get_dialogue_state(sender_id)


@router.post("/sessions")
async def create_session(sender_id: str, service: DialogueServiceDep) -> dict:
    return await service.create_session(sender_id)


@router.get("/sessions/current")
async def current_session(sender_id: str, service: DialogueServiceDep) -> dict:
    state = await service.repository.load_dialogue(sender_id)
    session = state.current_session()
    if session is None:
        return {"session_active": False, "sender_id": sender_id}
    return {
        "session_active": True,
        "sender_id": sender_id,
        "session_id": session.session_id,
        "started_at": session.started_at,
        "last_activity_at": session.last_activity_at,
        "turn_count": len(session.turns),
    }


# ── 辅助函数 ────────────────────────────────────────────────────

def _build_user_message(request: ChatRequest) -> UserMessage:
    obj = None
    if request.object:
        obj = FocusedObject(
            id=request.object.id,
            type=request.object.type,
            title=request.object.title,
            attributes=request.object.attributes,
        )
    msg_type = MessageType.OBJECT if obj else MessageType.TEXT
    return UserMessage(
        sender_id=request.sender_id,
        message_id="",
        type=msg_type,
        text=request.text,
        object=obj,
    )


def _build_chat_response(result) -> ChatResponse:
    bot_msgs = [
        ChatBotMessage(
            text=m.text,
            object=(
                ChatObject(id=m.object.id, type=m.object.type, title=m.object.title, attributes=m.object.attributes)
                if m.object else None
            ),
        )
        for m in result.messages
    ]
    return ChatResponse(
        sender_id=result.sender_id,
        message_id=result.message_id,
        messages=bot_msgs,
    )
