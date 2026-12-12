"""Tool (function calling) mà LLM được phép gọi.

Logic tool viết thuần Python (``search_knowledge``, ``get_datetime``) để test offline; phần
adapter cho Pipecat (``*_tool_schema`` + ``make_*_handler``) chỉ là lớp mỏng.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from typing import Any

from loguru import logger

from .config import AgentConfig
from .knowledge import KnowledgeBase

SEARCH_KNOWLEDGE = "search_knowledge"

# Callback (tên tool, tham số, kết quả) — bot.py dùng để ghi lượt gọi tool vào transcript.
OnToolCall = Callable[[str, dict[str, Any], dict[str, Any]], None]


def search_knowledge(kb: KnowledgeBase, cfg: AgentConfig, query: str) -> dict[str, Any]:
    """Kết quả trả cho LLM. Luôn có ``found``; khi found=false không có dữ liệu để bịa."""
    query = (query or "").strip()
    if not query:
        return {"found": False, "reason": "empty_query", "results": []}
    hits = kb.search(query, top_k=cfg.kb_top_k, min_score=cfg.kb_min_score)
    return {
        "found": bool(hits),
        "query": query,
        "results": [h.as_dict() for h in hits],
    }


def knowledge_tool_schema():
    from pipecat.adapters.llm.schemas.function_schema import FunctionSchema

    return FunctionSchema(
        name=SEARCH_KNOWLEDGE,
        description=(
            "Tìm câu trả lời trong tài liệu nội bộ. Gọi tool này cho mọi câu hỏi kiến thức "
            "trước khi trả lời."
        ),
        properties={
            "query": {
                "type": "string",
                "description": "Câu hỏi của người dùng, viết lại ngắn gọn, đủ từ khoá.",
            }
        },
        required=["query"],
    )


def make_knowledge_handler(kb: KnowledgeBase, cfg: AgentConfig, on_call: OnToolCall | None = None):
    async def handler(params) -> None:
        query = str(params.arguments.get("query", ""))
        result = search_knowledge(kb, cfg, query)
        logger.info(
            "tool={} query={!r} found={} top_score={}",
            SEARCH_KNOWLEDGE,
            query,
            result["found"],
            result["results"][0]["score"] if result["results"] else None,
        )
        if on_call:
            on_call(SEARCH_KNOWLEDGE, {"query": query}, result)
        await params.result_callback(result)

    return handler


# --------------------------------------------------------------------------- get_datetime
# Tool thứ hai (bài nâng cao B): dữ liệu thay đổi theo thời gian thực. LLM không biết hôm nay
# là ngày nào và hay tính sai ngày, nên mọi câu về ngày giờ / hạn chót đều đi qua tool này.

GET_DATETIME = "get_datetime"

# Việt Nam không dùng giờ mùa hè nên UTC+7 cố định là đủ; tránh zoneinfo vì Windows cần
# thêm gói tzdata.
VN_TZ = timezone(timedelta(hours=7), name="Asia/Ho_Chi_Minh")
WEEKDAYS_VI = ("Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật")
MAX_ADD_DAYS = 3650


def parse_date(text: str, today: date) -> date | None:
    """Nhận ``YYYY-MM-DD``, ``DD/MM/YYYY``, ``DD-MM-YYYY`` hoặc ``DD/MM`` (năm của ``today``)."""
    text = (text or "").strip()
    if not text:
        return None
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
    if m:
        y, mo, d = (int(g) for g in m.groups())
    else:
        m = re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})(?:[/.-](\d{4}))?", text)
        if not m:
            return None
        d, mo = int(m.group(1)), int(m.group(2))
        y = int(m.group(3)) if m.group(3) else today.year
    try:
        return date(y, mo, d)
    except ValueError:
        return None


def describe_date(d: date) -> dict[str, str]:
    return {
        "date": d.strftime("%d/%m/%Y"),
        "weekday": WEEKDAYS_VI[d.weekday()],
        "spoken": f"{WEEKDAYS_VI[d.weekday()]}, ngày {d.day} tháng {d.month} năm {d.year}",
    }


def get_datetime(
    base_date: str = "", add_days: int | str = 0, now: datetime | None = None
) -> dict[str, Any]:
    """Ngày giờ hiện tại ở Việt Nam, kèm phép cộng/trừ ngày tuỳ chọn.

    - Không tham số: trả ngày giờ hiện tại.
    - ``base_date`` + ``add_days``: tính ngày ``base_date + add_days`` (vd hạn phúc khảo).
    - Chỉ ``add_days``: tính từ hôm nay.
    """
    now = (now or datetime.now(VN_TZ)).astimezone(VN_TZ)
    today = now.date()
    result: dict[str, Any] = {
        "ok": True,
        "timezone": "Asia/Ho_Chi_Minh (UTC+7)",
        "now": {
            **describe_date(today),
            "time": now.strftime("%H:%M"),
            "spoken_time": f"{now.hour} giờ {now.minute:02d} phút",
        },
    }

    try:
        days = int(add_days or 0)
    except (TypeError, ValueError):
        return {"ok": False, "reason": "invalid_add_days", "add_days": add_days}
    if abs(days) > MAX_ADD_DAYS:
        return {"ok": False, "reason": "add_days_out_of_range", "add_days": days}

    base = today
    if str(base_date or "").strip():
        parsed = parse_date(str(base_date), today)
        if parsed is None:
            return {"ok": False, "reason": "invalid_date", "base_date": base_date}
        base = parsed

    if base != today or days:
        target = base + timedelta(days=days)
        result["base"] = describe_date(base)
        result["add_days"] = days
        result["target"] = {**describe_date(target), "days_from_today": (target - today).days}
    return result


def datetime_tool_schema():
    from pipecat.adapters.llm.schemas.function_schema import FunctionSchema

    return FunctionSchema(
        name=GET_DATETIME,
        description=(
            "Lấy ngày giờ hiện tại ở Việt Nam, hoặc tính một ngày bằng cách cộng/trừ số ngày. "
            "Gọi khi người dùng hỏi hôm nay ngày mấy, thứ mấy, mấy giờ, hoặc hỏi hạn chót "
            "(ví dụ hạn phúc khảo = ngày có điểm + số ngày lấy từ search_knowledge)."
        ),
        properties={
            "base_date": {
                "type": "string",
                "description": (
                    "Ngày gốc dạng DD/MM/YYYY. Bỏ trống để dùng hôm nay. "
                    "Thiếu năm thì ghi DD/MM, tool lấy năm hiện tại."
                ),
            },
            "add_days": {
                "type": "integer",
                "description": "Số ngày cộng thêm vào ngày gốc (số âm để lùi). Mặc định 0.",
            },
        },
        required=[],
    )


def make_datetime_handler(
    clock: Callable[[], datetime] | None = None, on_call: OnToolCall | None = None
):
    async def handler(params) -> None:
        args = dict(params.arguments or {})
        result = get_datetime(
            base_date=str(args.get("base_date") or ""),
            add_days=args.get("add_days") or 0,
            now=clock() if clock else None,
        )
        logger.info("tool={} args={} ok={}", GET_DATETIME, args, result["ok"])
        if on_call:
            on_call(GET_DATETIME, args, result)
        await params.result_callback(result)

    return handler
