"""对话状态聚合根 —— 阶段 2.3 实现。

DialogueState 是整个对话引擎操作的唯一聚合根对象。

契约 B 约束的方法签名：
- current_activating_task() → TaskContext | SystemContext | None
- current_session() → Session | None
- start_session() → Session
- close_session()
- reset_running_state_for_new_session()
- start_turn(user_message) → Turn
- commit_pending_turn()
- start_active_business_task(TaskContext)
- interrupted_activating_task()
- resumed_interrupted_business_task(flow_id?) → bool
- end_activating_task()
- start_active_system_task(SystemContext)
- end_activating_system_task()
- set_slots(dict)
- remove_slot(key)
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field

from agent.config.settings import settings
from agent.domain.messages import BotMessage, FocusedObject, UserMessage
from agent.domain.contexts import SystemContext, TaskContext


# ── Turn / Session ──────────────────────────────────────────────


@dataclass(slots=True)
class Turn:
    """一轮对话。"""

    turn_id: str
    user_message: UserMessage
    bot_messages: list[BotMessage] = field(default_factory=list)

    def to_dict(self) -> dict:
        """序列化为字典，递归序列化内嵌的 UserMessage 和 BotMessage。"""
        return {
            "turn_id": self.turn_id,
            "user_message": self.user_message.to_dict(),
            "bot_messages": [m.to_dict() for m in self.bot_messages],
        }

    @classmethod
    def from_dict(cls, d: dict) -> Turn:
        """从字典反序列化，递归还原内嵌消息对象。"""
        return cls(
            turn_id=d["turn_id"],
            user_message=UserMessage.from_dict(d["user_message"]),
            bot_messages=[
                BotMessage.from_dict(m) for m in d.get("bot_messages", [])
            ],
        )


@dataclass(slots=True)
class Session:
    """一次会话 —— 60 分钟超时自动关闭。"""

    session_id: str
    started_at: float
    last_activity_at: float
    closed_at: float | None = None
    turns: list[Turn] = field(default_factory=list)

    def add_turn(self, turn: Turn) -> None:
        """追加一轮对话并刷新最后活动时间。"""
        self.turns.append(turn)
        self.last_activity_at = time.time()

    def is_expired(self, timeout_seconds: int | None = None) -> bool:
        """会话是否已过期（已关闭或超过超时时间）。"""
        if self.closed_at is not None:
            return True
        timeout = timeout_seconds or settings.SESSION_TIMEOUT
        return (time.time() - self.last_activity_at) > timeout

    def close(self) -> None:
        """关闭会话，记录关闭时间戳。"""
        self.closed_at = time.time()

    def to_dict(self) -> dict:
        """序列化会话，包含所有 Turn 的完整历史。"""
        return {
            "session_id": self.session_id,
            "started_at": self.started_at,
            "last_activity_at": self.last_activity_at,
            "closed_at": self.closed_at,
            "turns": [t.to_dict() for t in self.turns],
        }

    @classmethod
    def from_dict(cls, d: dict) -> Session:
        """从字典反序列化会话及其所有 Turn。"""
        return cls(
            session_id=d["session_id"],
            started_at=d.get("started_at", 0.0),
            last_activity_at=d.get("last_activity_at", 0.0),
            closed_at=d.get("closed_at"),
            turns=[Turn.from_dict(t) for t in d.get("turns", [])],
        )


# ── DialogueState 聚合根 ────────────────────────────────────────


@dataclass(slots=True)
class DialogueState:
    """对话聚合根 —— 整个引擎操作的唯一状态对象。"""

    sender_id: str

    # 流程相关
    active_task: TaskContext | None = None
    interrupted_active_tasks: list[TaskContext] = field(default_factory=list)
    active_system_task: SystemContext | None = None

    # 卡片相关
    focused_object: FocusedObject | None = None

    # 会话相关
    sessions: list[Session] = field(default_factory=list)
    current_session_id: str | None = None
    pending_turn: Turn | None = None

    # ── 会话管理（契约 B：4 个方法） ────────────────────────────

    def current_session(self) -> Session | None:
        """返回当前活跃 Session，过期则自动关闭并清空引用。"""
        if self.current_session_id is None:
            return None
        for s in self.sessions:
            if s.session_id == self.current_session_id:
                if s.is_expired():
                    s.close()
                    self.current_session_id = None
                    return None
                return s
        return None

    def start_session(self) -> Session:
        """开启新会话。如有活跃会话则先关闭。"""
        existing = self.current_session()
        if existing is not None and existing.closed_at is None:
            existing.close()

        session = Session(
            session_id=str(uuid.uuid4()),
            started_at=time.time(),
            last_activity_at=time.time(),
        )
        self.sessions.append(session)
        self.current_session_id = session.session_id
        self.reset_running_state_for_new_session()
        return session

    def close_session(self) -> None:
        """手动关闭当前会话。"""
        session = self.current_session()
        if session is not None:
            session.close()
        self.pending_turn = None

    def reset_running_state_for_new_session(self) -> None:
        """新会话开始时重置流程状态。"""
        self.active_task = None
        self.interrupted_active_tasks.clear()
        self.active_system_task = None
        self.focused_object = None
        self.pending_turn = None

    # ── 轮次管理（契约 B：2 个方法） ────────────────────────────

    def start_turn(self, user_message: UserMessage) -> Turn:
        """创建新 Turn 并置为 pending_turn。"""
        turn = Turn(
            turn_id=str(uuid.uuid4()),
            user_message=user_message,
        )
        self.pending_turn = turn
        return turn

    def commit_pending_turn(self) -> None:
        """将 pending_turn 写入当前 Session。"""
        if self.pending_turn is None:
            return
        session = self.current_session()
        if session is None:
            session = self.start_session()
        session.add_turn(self.pending_turn)
        self.pending_turn = None

    # ── 业务流程管理（契约 B：5 个方法） ─────────────────────────

    def start_active_business_task(self, task: TaskContext) -> None:
        """设置活跃业务流程。"""
        self.active_task = task

    def interrupted_activating_task(self) -> None:
        """中断当前业务任务 → LIFO 入栈，然后置空。"""
        if self.active_task is not None:
            self.interrupted_active_tasks.append(self.active_task)
            self.active_task = None

    def resumed_interrupted_business_task(
        self, flow_id: str | None = None
    ) -> bool:
        """从中断栈中恢复业务任务。

        flow_id=None → LIFO 弹出栈顶；
        flow_id 指定 → 精确查找并弹出。
        """
        if not self.interrupted_active_tasks:
            return False

        if flow_id is None:
            self.active_task = self.interrupted_active_tasks.pop()
            return True

        for i, task in enumerate(self.interrupted_active_tasks):
            if task.flow_id == flow_id:
                self.active_task = task
                del self.interrupted_active_tasks[i]
                return True
        return False

    def end_activating_task(self) -> None:
        """结束当前活跃任务（不等同于入栈）。"""
        if self.active_system_task is not None:
            self.active_system_task = None
        if self.active_task is not None:
            self.active_task = None

    def current_activating_task(self) -> TaskContext | SystemContext | None:
        """当前活跃任务 —— 系统任务优先于业务任务。"""
        if self.active_system_task is not None:
            return self.active_system_task
        return self.active_task

    # ── 系统流程管理（契约 B：2 个方法） ─────────────────────────

    def start_active_system_task(self, ctx: SystemContext) -> None:
        """激活系统流程。"""
        self.active_system_task = ctx

    def end_activating_system_task(self) -> None:
        """结束当前系统流程。"""
        self.active_system_task = None

    # ── 槽位管理（契约 B：2 个方法） ────────────────────────────

    def set_slots(self, slot_updates: dict) -> None:
        """将槽位合并到 active_task.slots。active_task 为 None 时静默忽略。"""
        if self.active_task is not None:
            self.active_task.slots.update(slot_updates)

    def remove_slot(self, key: str) -> None:
        """从 active_task.slots 中删除指定键。"""
        if self.active_task is not None and key in self.active_task.slots:
            del self.active_task.slots[key]

    # ── 卡片对象管理 ────────────────────────────────────────────

    def set_focused_object(self, obj: FocusedObject) -> None:
        """设置当前关注的业务对象。"""
        self.focused_object = obj

    # ── JSON 序列化 / 反序列化 ──────────────────────────────────

    def to_dict(self) -> dict:
        """序列化聚合根完整状态，包含所有流程、会话及卡片数据。"""
        return {
            "sender_id": self.sender_id,
            "active_task": self.active_task.to_dict() if self.active_task else None,
            "interrupted_active_tasks": [
                t.to_dict() for t in self.interrupted_active_tasks
            ],
            "active_system_task": (
                self.active_system_task.to_dict()
                if self.active_system_task
                else None
            ),
            "focused_object": (
                self.focused_object.to_dict() if self.focused_object else None
            ),
            "sessions": [s.to_dict() for s in self.sessions],
            "current_session_id": self.current_session_id,
            "pending_turn": (
                self.pending_turn.to_dict() if self.pending_turn else None
            ),
        }

    @classmethod
    def from_dict(cls, d: dict) -> DialogueState:
        """从字典还原聚合根，使用 SystemContext 多态反序列化。"""
        from agent.domain.contexts import SystemContext

        return cls(
            sender_id=d["sender_id"],
            active_task=(
                TaskContext.from_dict(d["active_task"])
                if d.get("active_task")
                else None
            ),
            interrupted_active_tasks=[
                TaskContext.from_dict(t) for t in d.get("interrupted_active_tasks", [])
            ],
            active_system_task=(
                SystemContext.from_dict(d["active_system_task"])
                if d.get("active_system_task")
                else None
            ),
            focused_object=(
                FocusedObject.from_dict(d["focused_object"])
                if d.get("focused_object")
                else None
            ),
            sessions=[Session.from_dict(s) for s in d.get("sessions", [])],
            current_session_id=d.get("current_session_id"),
            pending_turn=(
                Turn.from_dict(d["pending_turn"])
                if d.get("pending_turn")
                else None
            ),
        )
