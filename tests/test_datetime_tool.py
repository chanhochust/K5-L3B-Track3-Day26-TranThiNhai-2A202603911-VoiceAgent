"""Tool thứ hai get_datetime (bài nâng cao B): logic thuần Python, test với đồng hồ cố định."""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from voice_agent.config import load_config
from voice_agent.prompts import build_system_prompt
from voice_agent.services import build_llm
from voice_agent.tools import (
    GET_DATETIME,
    SEARCH_KNOWLEDGE,
    datetime_tool_schema,
    get_datetime,
    make_datetime_handler,
    make_knowledge_handler,
    parse_date,
)

# 12/12/2026 07:05 UTC = 14:05 giờ Việt Nam, Thứ Bảy.
FIXED_NOW = datetime(2026, 12, 12, 7, 5, tzinfo=UTC)


def test_now_without_args_uses_vietnam_time():
    r = get_datetime(now=FIXED_NOW)
    assert r["ok"] is True
    assert r["now"]["date"] == "12/12/2026"
    assert r["now"]["weekday"] == "Thứ Bảy"
    assert r["now"]["time"] == "14:05"
    assert r["now"]["spoken_time"] == "14 giờ 05 phút"
    assert "target" not in r


def test_utc_late_evening_is_next_day_in_vietnam():
    r = get_datetime(now=datetime(2026, 12, 31, 18, 30, tzinfo=UTC))
    assert r["now"]["date"] == "01/01/2027"
    assert r["now"]["time"] == "01:30"


def test_deadline_from_base_date():
    # Hạn phúc khảo: điểm cập nhật 10/12/2026 + 7 ngày.
    r = get_datetime(base_date="10/12/2026", add_days=7, now=FIXED_NOW)
    assert r["target"]["date"] == "17/12/2026"
    assert r["target"]["weekday"] == "Thứ Năm"
    assert r["target"]["days_from_today"] == 5
    assert r["base"]["date"] == "10/12/2026"


def test_add_days_from_today_crosses_year():
    r = get_datetime(add_days=30, now=FIXED_NOW)
    assert r["target"]["date"] == "11/01/2027"
    assert r["target"]["days_from_today"] == 30


def test_negative_days_and_string_number():
    r = get_datetime(add_days="-12", now=FIXED_NOW)
    assert r["target"]["date"] == "30/11/2026"
    assert r["target"]["days_from_today"] == -12


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("2027-01-05", date(2027, 1, 5)),
        ("5/1/2027", date(2027, 1, 5)),
        ("05-01-2027", date(2027, 1, 5)),
        ("5/1", date(2026, 1, 5)),  # thiếu năm -> năm hiện tại
        ("29/02/2028", date(2028, 2, 29)),
    ],
)
def test_parse_date_formats(text, expected):
    assert parse_date(text, date(2026, 12, 12)) == expected


@pytest.mark.parametrize("text", ["", "ngày mai", "31/02/2026", "13/13/2026", "2026/12/12"])
def test_parse_date_rejects_invalid(text):
    assert parse_date(text, date(2026, 12, 12)) is None


def test_invalid_input_returns_reason_not_exception():
    assert get_datetime(base_date="ngày mai", now=FIXED_NOW) == {
        "ok": False,
        "reason": "invalid_date",
        "base_date": "ngày mai",
    }
    assert get_datetime(add_days="bảy", now=FIXED_NOW)["reason"] == "invalid_add_days"
    assert get_datetime(add_days=100000, now=FIXED_NOW)["reason"] == "add_days_out_of_range"


def test_schema_has_no_required_args():
    schema = datetime_tool_schema()
    assert schema.name == GET_DATETIME
    assert schema.required == []
    assert set(schema.properties) == {"base_date", "add_days"}


def test_both_tools_register_on_llm(base_env):
    from voice_agent.knowledge import KnowledgeBase

    cfg = load_config(base_env)
    llm = build_llm(cfg, "x")
    kb = KnowledgeBase.from_file(cfg.knowledge_path)
    llm.register_function(SEARCH_KNOWLEDGE, make_knowledge_handler(kb, cfg))
    llm.register_function(GET_DATETIME, make_datetime_handler())
    assert llm.has_function(SEARCH_KNOWLEDGE)
    assert llm.has_function(GET_DATETIME)


class _Params:
    def __init__(self, arguments):
        self.arguments = arguments
        self.result = None

    async def result_callback(self, result):
        self.result = result


async def test_datetime_handler_returns_result_and_reports_call():
    calls = []
    handler = make_datetime_handler(clock=lambda: FIXED_NOW, on_call=lambda *c: calls.append(c))
    params = _Params({"base_date": "10/12/2026", "add_days": 7})
    await handler(params)
    assert params.result["target"]["date"] == "17/12/2026"
    assert calls == [(GET_DATETIME, {"base_date": "10/12/2026", "add_days": 7}, params.result)]


async def test_datetime_handler_accepts_empty_arguments():
    params = _Params({})
    await make_datetime_handler(clock=lambda: FIXED_NOW)(params)
    assert params.result["now"]["date"] == "12/12/2026"


async def test_knowledge_handler_reports_call(base_env):
    from voice_agent.knowledge import KnowledgeBase

    cfg = load_config(base_env)
    kb = KnowledgeBase.from_file(cfg.knowledge_path)
    calls = []
    params = _Params({"query": "câu hỏi"})
    await make_knowledge_handler(kb, cfg, on_call=lambda *c: calls.append(c))(params)
    assert calls == [(SEARCH_KNOWLEDGE, {"query": "câu hỏi"}, params.result)]


def test_system_prompt_routes_between_tools(base_env):
    prompt = build_system_prompt(load_config(base_env))
    assert SEARCH_KNOWLEDGE in prompt
    assert GET_DATETIME in prompt
    assert "add_days" in prompt  # hướng dẫn tính hạn chót bằng tool, không tự cộng ngày


def test_system_prompt_forbids_reusing_old_time(base_env):
    # Lỗi B2 (phiên 0d25faed): LLM dùng lại giờ của lượt trước nên đọc lệch 1 phút.
    prompt = build_system_prompt(load_config(base_env))
    assert "MỖI LẦN" in prompt
    assert "KHÔNG dùng lại kết quả get_datetime cũ" in prompt
