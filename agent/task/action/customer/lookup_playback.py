"""播放进度查询 Action —— 阶段 4.5 实现。"""

from __future__ import annotations

from typing import TYPE_CHECKING

from agent.infrastructure.http_client import api_client
from agent.task.action.base import ActionResult, BaseAction

if TYPE_CHECKING:
    from agent.domain.state import DialogueState


class ActionLookupPlayback(BaseAction):
    """查播放进度：搜索专辑 → 查收听进度 → 回填槽位。"""

    async def run(self, state: DialogueState, action_kwargs: dict | None = None) -> ActionResult:
        keyword = state.active_task.slots.get("search_keyword")
        album_id = state.active_task.slots.get("album_id")

        if keyword and not album_id:
            r = await api_client.get("/search", params={
                "keyword": keyword, "searchType": "album", "pageSize": 3,
            }, user_id=state.sender_id)
            albums = r.json().get("data", {}).get("list", [])
            if not albums:
                return ActionResult(messages=[], slot_updates={
                    "progress_query_error": f"未找到与'{keyword}'相关的内容"
                })
            album_id = albums[0].get("targetId") or albums[0].get("albumId")

        params: dict = {"pageSize": 5}
        if album_id:
            params["albumId"] = album_id
        r = await api_client.get("/listening-progress", params=params, user_id=state.sender_id)
        items = r.json().get("data", {}).get("list", [])

        if not items:
            msg = f"未找到'{keyword}'的收听记录" if keyword else "暂无收听记录"
            return ActionResult(messages=[], slot_updates={"progress_query_error": msg})

        if album_id and items:
            item = items[0]
            return ActionResult(messages=[], slot_updates={
                "album_id": item.get("albumId", album_id),
                "album_title": item.get("albumTitle", ""),
                "track_title": item.get("trackTitle", ""),
                "position_seconds": item.get("positionSeconds", 0),
                "duration_seconds": item.get("durationSeconds", 0),
                "finished_flag": item.get("finishedFlag", 0),
                "last_played_at": item.get("lastPlayedAt", ""),
            })
        else:
            lines = ["最近播放记录："]
            for i, item in enumerate(items[:5]):
                pct = round(item.get("positionSeconds", 0) / max(item.get("durationSeconds", 1), 1) * 100)
                lines.append(
                    f"{i+1}.《{item.get('albumTitle', '')}》- {item.get('trackTitle', '')} "
                    f"· 进度{pct}% · {item.get('lastPlayedAt', '')}"
                )
            return ActionResult(messages=[], slot_updates={
                "progress_summary": "\n".join(lines),
                "progress_list_json": str(items),
            })
