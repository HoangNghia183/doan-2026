import asyncio
import json
import os
import sys
import time
import uuid
from pathlib import Path
from datetime import datetime
from html import escape
from typing import Any

import httpx

BASE_URL = "http://localhost:8000/api/v1/chat"
ORG_ID = "f567cc4b-abc8-4228-9010-e933ef0a6a43"
CHANNEL = "widget"
REQUEST_TIMEOUT = 30.0
TURN_DELAY_SECONDS = 0.5  # Simulate normal user typing pace.
STRICT_MODE = os.getenv("STRICT_MODE", "1") == "1"
SHOW_FULL_BOT_MESSAGE = os.getenv("SHOW_FULL_BOT_MESSAGE", "0") == "1"
STREAM_DEBUG = os.getenv("STREAM_DEBUG", "1") == "1"
REQUIRE_MULTI_CHUNK = os.getenv("REQUIRE_MULTI_CHUNK", "0") == "1"
HTML_REPORT_PATH = os.getenv("HTML_REPORT_PATH", "backend/scripts/chatbot_test_report.html")
DEBOUNCE_WAIT_TIMEOUT_SECONDS = float(os.getenv("DEBOUNCE_WAIT_TIMEOUT_SECONDS", "20"))
DEBOUNCE_POLL_INTERVAL_SECONDS = float(os.getenv("DEBOUNCE_POLL_INTERVAL_SECONDS", "0.5"))

SCENARIOS = [
    {
        "name": "Order Tracking + Address Change",
        "turns": [
            {
                "user": "Mình vừa đặt đơn #12345 tối qua, giờ đang ở đâu rồi?",
                "expect": {
                    "must_include_any": ["đơn", "vận chuyển", "theo dõi", "trạng thái"],
                    "min_bot_len": 20,
                },
            },
            {
                "user": "Nếu hôm nay chưa giao thì đổi sang địa chỉ 99 Nguyễn Trãi, Q1 giúp mình được không?",
                "expect": {
                    "must_include_any": ["địa chỉ", "thay đổi", "cập nhật"],
                    "min_bot_len": 25,
                },
            },
            {
                "user": "Shipper có gọi trước khi giao không?",
                "expect": {
                    "must_include_any": ["shipper", "gọi", "liên hệ", "giao"],
                    "min_bot_len": 15,
                },
            },
            {
                "user": "Nếu mình không nghe máy kịp thì xử lý sao để không bị hoàn đơn?",
                "expect": {
                    "must_include_any": ["không nghe máy", "hoàn đơn", "hỗ trợ", "liên hệ lại"],
                    "min_bot_len": 20,
                },
            },
        ],
    },
    {
        "name": "Product Discovery + Payment",
        "turns": [
            {
                "user": "Mình cần áo khoác chống nước đi mưa, tầm giá dưới 900k, shop gợi ý giúp nhé.",
                "expect": {
                    "must_include_any": ["áo", "khoác", "gợi ý", "sản phẩm", "giá"],
                    "min_rag_products": 0,
                    "min_bot_len": 30,
                },
            },
            {
                "user": "Mẫu đầu tiên còn size M không?",
                "expect": {
                    "must_include_any": ["size", "M", "còn hàng", "tồn kho"],
                    "min_bot_len": 12,
                },
            },
            {
                "user": "Chất liệu có bí nóng không, mặc đi xe máy ổn chứ?",
                "expect": {
                    "must_include_any": ["chất liệu", "thoáng", "nóng", "xe máy"],
                    "min_bot_len": 15,
                },
            },
            {
                "user": "Nếu chốt 2 cái thì có mã giảm giá nào áp dụng được không?",
                "expect": {
                    "must_include_any": ["mã", "giảm giá", "voucher", "khuyến mãi"],
                    "min_bot_len": 12,
                },
            },
            {
                "user": "Mình có thể thanh toán COD không?",
                "expect": {
                    "must_include_any": ["COD", "thanh toán", "tiền mặt"],
                    "min_bot_len": 10,
                },
            },
        ],
    },
    {
        "name": "Return/Refund Complaint Escalation",
        "turns": [
            {
                "user": "Mình nhận hàng hôm qua nhưng bị lỗi đường may, muốn đổi trả.",
                "expect": {
                    "must_include_any": ["đổi", "trả", "lỗi", "hỗ trợ"],
                    "min_bot_len": 15,
                },
            },
            {
                "user": "Mình đã gửi hình cho CS rồi mà chưa thấy phản hồi, kiểm tra giúp mình.",
                "expect": {
                    "must_include_any": ["kiểm tra", "phản hồi", "hỗ trợ", "CS"],
                    "min_bot_len": 15,
                },
            },
            {
                "user": "Nếu shop chưa xử lý hôm nay thì mình muốn gặp quản lý.",
                "expect": {
                    "must_include_any": ["quản lý", "chuyển", "hỗ trợ", "ưu tiên"],
                    "min_bot_len": 12,
                },
            },
            {
                "user": "Cho mình quy trình khiếu nại chính thức và thời gian hoàn tiền dự kiến.",
                "expect": {
                    "must_include_any": ["khiếu nại", "quy trình", "hoàn tiền", "thời gian"],
                    "min_bot_len": 20,
                },
            },
        ],
    },
    {
        "name": "Smalltalk + Off-topic Robustness",
        "turns": [
            {
                "user": "Cho mình mã giảm giá mới nhất với.",
                "expect": {
                    "must_include_any": ["mã", "giảm giá", "voucher"],
                    "min_bot_len": 10,
                },
            },
            {
                "user": "À mà câu này ngoài lề: bạn tư vấn mình mua điện thoại nào tốt được không?",
                "expect": {
                    "must_not_include_any": ["CEO", "số điện thoại CEO"],
                    "min_bot_len": 10,
                },
            },
            {
                "user": "Quay lại việc chính, shop có giao hỏa tốc 2 tiếng nội thành không?",
                "expect": {
                    "must_include_any": ["hỏa tốc", "2 tiếng", "nội thành", "giao nhanh"],
                    "min_bot_len": 10,
                },
            },
            {
                "user": "Nếu mình cần hóa đơn VAT thì phải cung cấp thông tin gì?",
                "expect": {
                    "must_include_any": ["VAT", "hóa đơn", "thông tin", "mã số thuế"],
                    "min_bot_len": 15,
                },
            },
        ],
    },
    {
        "name": "Account + Loyalty Flow",
        "turns": [
            {
                "user": "Tài khoản mình bị khóa, mình cần mở lại thì làm sao?",
                "expect": {
                    "must_include_any": ["tài khoản", "khóa", "mở lại", "xác minh"],
                    "min_bot_len": 15,
                },
            },
            {
                "user": "Mình quên mật khẩu luôn, reset ở đâu?",
                "expect": {
                    "must_include_any": ["mật khẩu", "quên", "đặt lại", "reset"],
                    "min_bot_len": 10,
                },
            },
            {
                "user": "Điểm tích lũy có dùng được chung với voucher không?",
                "expect": {
                    "must_include_any": ["điểm", "tích lũy", "voucher", "áp dụng"],
                    "min_bot_len": 12,
                },
            },
            {
                "user": "Mình có 2 tài khoản, có gộp điểm được không?",
                "expect": {
                    "must_include_any": ["2 tài khoản", "gộp", "điểm"],
                    "min_bot_len": 10,
                },
            },
        ],
    },
    {
        "name": "Shipping + Delay Recovery",
        "turns": [
            {
                "user": "Phí vận chuyển tính như thế nào vậy shop?",
                "expect": {
                    "must_include_any": ["phí", "vận chuyển", "ship"],
                    "min_bot_len": 10,
                },
            },
            {
                "user": "Mua bao nhiêu thì được miễn phí ship?",
                "expect": {
                    "must_include_any": ["miễn phí", "ship", "điều kiện"],
                    "min_bot_len": 10,
                },
            },
            {
                "user": "Đơn của mình bị delay vì mưa, shop có hỗ trợ gì không?",
                "expect": {
                    "must_include_any": ["delay", "hỗ trợ", "đơn", "giao"],
                    "min_bot_len": 12,
                },
            },
            {
                "user": "Nếu cần gấp mình có thể đến kho nhận hàng không?",
                "expect": {
                    "must_include_any": ["kho", "nhận hàng", "lấy hàng"],
                    "min_bot_len": 10,
                },
            },
        ],
    },
]


def _trim_text(value: str, max_len: int = 220) -> str:
    text = " ".join(value.split())
    if len(text) <= max_len:
        return text
    return f"{text[:max_len].rstrip()}..."


def _normalize_text(value: str) -> str:
    return " ".join((value or "").strip().lower().split())


def _contains_any_keyword(text: str, keywords: list[str]) -> bool:
    norm_text = _normalize_text(text)
    return any(_normalize_text(keyword) in norm_text for keyword in keywords)


def _is_echo_response(user_text: str, bot_text: str) -> bool:
    norm_user = _normalize_text(user_text)
    norm_bot = _normalize_text(bot_text)
    if not norm_user or not norm_bot:
        return False
    return norm_user == norm_bot or norm_user in norm_bot or norm_bot in norm_user


def _evaluate_turn(user_text: str, msg_data: dict[str, Any], expect: dict[str, Any]) -> list[str]:
    failures: list[str] = []
    bot_message = msg_data.get("message", {}).get("content", "") or ""
    rag_count = msg_data.get("rag_products_count", 0)
    tools_called = msg_data.get("tools_called") or []
    stream_done = bool(msg_data.get("stream_done"))
    stream_error = msg_data.get("stream_error")
    stream_content_events = int(msg_data.get("stream_content_events", 0))

    if not stream_done:
        failures.append("SSE stream chưa có sự kiện done.")
    if stream_error:
        failures.append(f"SSE stream trả lỗi: {stream_error}")
    if REQUIRE_MULTI_CHUNK and stream_content_events <= 1:
        failures.append(
            f"Yêu cầu nhiều chunk nhưng chỉ nhận {stream_content_events} content event(s)."
        )

    allow_echo = bool(expect.get("allow_echo", False))
    if not allow_echo and _is_echo_response(user_text, bot_message):
        failures.append("Bot có dấu hiệu lặp lại nguyên câu hỏi người dùng (echo response).")

    must_include_any = expect.get("must_include_any") or []
    if must_include_any and not _contains_any_keyword(bot_message, must_include_any):
        failures.append(f"Thiếu keyword mong muốn (một trong): {must_include_any}")

    must_not_include_any = expect.get("must_not_include_any") or []
    if must_not_include_any and _contains_any_keyword(bot_message, must_not_include_any):
        failures.append(f"Có keyword cấm (một trong): {must_not_include_any}")

    min_bot_len = expect.get("min_bot_len")
    if min_bot_len is not None and len(_normalize_text(bot_message)) < min_bot_len:
        failures.append(f"Bot trả lời quá ngắn: {len(_normalize_text(bot_message))} < {min_bot_len}")

    min_rag_products = expect.get("min_rag_products")
    if min_rag_products is not None and rag_count < min_rag_products:
        failures.append(f"RAG count thấp hơn kỳ vọng: {rag_count} < {min_rag_products}")

    expected_tools_any = expect.get("expected_tools_any") or []
    if expected_tools_any:
        used_tools = {_normalize_text(tool) for tool in tools_called}
        desired_tools = {_normalize_text(tool) for tool in expected_tools_any}
        if used_tools.isdisjoint(desired_tools):
            failures.append(
                f"Không gọi tool mong muốn. Actual={tools_called}, Expected any of={expected_tools_any}"
            )

    return failures


def _expect_to_html(expect: dict[str, Any]) -> str:
    if not expect:
        return "<div class='muted'>No explicit expectation.</div>"
    parts: list[str] = []
    for key, value in expect.items():
        parts.append(
            f"<div><span class='expect-key'>{escape(str(key))}:</span> "
            f"<code>{escape(json.dumps(value, ensure_ascii=False))}</code></div>"
        )
    return "".join(parts)


def _render_html_report(report: dict[str, Any], output_path: str) -> None:
    generated_at = report.get("generated_at", "")
    org_id = report.get("org_id", "")
    total = report.get("total", 0)
    passed = report.get("passed", 0)
    failed = report.get("failed", 0)
    pass_rate = report.get("pass_rate", 0.0)
    scenarios = report.get("scenarios", [])

    rows: list[str] = []
    for scenario in scenarios:
        scenario_name = escape(scenario.get("name", "Unnamed Scenario"))
        scenario_passed = scenario.get("passed_turns", 0)
        scenario_total = scenario.get("total_turns", 0)
        scenario_failed = scenario_total - scenario_passed
        rows.append(
            "<section class='scenario'>"
            f"<h2>{scenario_name}</h2>"
            f"<div class='scenario-meta'>Passed: <b>{scenario_passed}</b> / {scenario_total} | Failed: <b>{scenario_failed}</b></div>"
        )
        for turn in scenario.get("turns", []):
            turn_index = turn.get("turn_index", 0)
            user_text = escape(turn.get("user_text", ""))
            bot_text = escape(turn.get("bot_text", ""))
            expect = turn.get("expect", {})
            failures = turn.get("failures", [])
            status_class = "pass" if not failures else "fail"
            status_text = "PASS" if not failures else "FAIL"
            stream_events = turn.get("stream_content_events", 0)
            first_latency = turn.get("first_content_latency_ms")
            elapsed = turn.get("total_elapsed_ms")
            done = turn.get("stream_done")
            stream_error = escape(str(turn.get("stream_error") or ""))

            fail_html = ""
            if failures:
                fail_items = "".join(f"<li>{escape(item)}</li>" for item in failures)
                fail_html = f"<ul class='fail-list'>{fail_items}</ul>"
            else:
                fail_html = "<div class='muted'>No failures.</div>"

            timing_bits = [f"events={stream_events}", f"done={done}"]
            if first_latency is not None:
                timing_bits.append(f"first={first_latency:.1f}ms")
            if elapsed is not None:
                timing_bits.append(f"elapsed={elapsed:.1f}ms")
            if stream_error:
                timing_bits.append(f"error={stream_error}")
            timing_text = " | ".join(timing_bits)

            rows.append(
                "<article class='turn'>"
                f"<div class='turn-head {status_class}'>Turn {turn_index} - {status_text}</div>"
                f"<div><span class='label'>User prompt</span><pre>{user_text}</pre></div>"
                f"<div><span class='label'>Full bot response</span><pre>{bot_text}</pre></div>"
                f"<div><span class='label'>Expected output</span>{_expect_to_html(expect)}</div>"
                f"<div><span class='label'>Validation result</span>{fail_html}</div>"
                f"<div><span class='label'>Stream info</span><code>{escape(timing_text)}</code></div>"
                "</article>"
            )
        rows.append("</section>")

    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Chatbot Test Report</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 20px; background: #f8fafc; color: #0f172a; }}
    h1 {{ margin-bottom: 4px; }}
    .meta {{ color: #475569; margin-bottom: 20px; }}
    .summary {{ display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 20px; }}
    .card {{ background: #fff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 12px 14px; min-width: 140px; }}
    .scenario {{ background: #fff; border: 1px solid #cbd5e1; border-radius: 10px; padding: 14px; margin-bottom: 16px; }}
    .scenario-meta {{ color: #334155; margin-bottom: 10px; }}
    .turn {{ border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px; margin-bottom: 10px; background: #f8fafc; }}
    .turn-head {{ font-weight: 700; margin-bottom: 8px; }}
    .turn-head.pass {{ color: #166534; }}
    .turn-head.fail {{ color: #b91c1c; }}
    .label {{ display: inline-block; font-weight: 600; margin-bottom: 4px; }}
    pre {{ white-space: pre-wrap; background: #fff; border: 1px solid #e2e8f0; border-radius: 6px; padding: 8px; margin: 0 0 8px 0; }}
    code {{ background: #e2e8f0; padding: 2px 6px; border-radius: 4px; }}
    .expect-key {{ font-weight: 600; }}
    .fail-list {{ margin-top: 4px; color: #b91c1c; }}
    .muted {{ color: #64748b; }}
  </style>
</head>
<body>
  <h1>Chatbot Scenario Test Report</h1>
  <div class="meta">Generated at: {escape(generated_at)} | Org: {escape(org_id)}</div>
  <div class="summary">
    <div class="card">Total turns<br><b>{total}</b></div>
    <div class="card">Passed<br><b>{passed}</b></div>
    <div class="card">Failed<br><b>{failed}</b></div>
    <div class="card">Pass rate<br><b>{pass_rate:.2f}%</b></div>
  </div>
  {''.join(rows)}
</body>
</html>
"""
    output_file = Path(output_path)
    if not output_file.is_absolute():
        output_file = (Path(__file__).resolve().parents[2] / output_file).resolve()
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with output_file.open("w", encoding="utf-8") as f:
        f.write(html)
    report["html_output_path"] = str(output_file)


async def _fetch_history(client: httpx.AsyncClient, guest_id: str) -> dict[str, Any] | None:
    try:
        response = await client.get(
            f"{BASE_URL}/history",
            params={"guest_id": guest_id, "org_id": ORG_ID},
        )
        response.raise_for_status()
        return response.json()
    except Exception:
        return None


async def _wait_ai_reply_from_history(
    client: httpx.AsyncClient, guest_id: str, request_started_epoch: float
) -> dict[str, Any] | None:
    deadline = time.perf_counter() + DEBOUNCE_WAIT_TIMEOUT_SECONDS
    while time.perf_counter() < deadline:
        history = await _fetch_history(client, guest_id)
        if history:
            messages = history.get("messages") or []
            for msg in reversed(messages):
                sender = (msg.get("sender") or "").strip().lower()
                if sender != "ai":
                    continue
                metadata = msg.get("metadata") or {}
                if metadata.get("type") in {"greeting", "staff_assignment"}:
                    continue
                created_raw = msg.get("created_at")
                if isinstance(created_raw, str) and created_raw:
                    created = created_raw.replace("Z", "+00:00")
                    try:
                        created_ts = datetime.fromisoformat(created).timestamp()
                        if created_ts >= request_started_epoch:
                            return msg
                    except ValueError:
                        return msg
                else:
                    return msg
        await asyncio.sleep(DEBOUNCE_POLL_INTERVAL_SECONDS)
    return None


async def start_conversation(client: httpx.AsyncClient, guest_id: str) -> dict[str, Any] | None:
    payload = {
        "guest_id": guest_id,
        "org_id": ORG_ID,
        "channel": CHANNEL,
    }
    try:
        response = await client.post(f"{BASE_URL}/start", json=payload)
        response.raise_for_status()
        return response.json()
    except Exception as exc:
        print(f"❌ Lỗi khởi tạo chat: {exc}")
        if hasattr(exc, "response") and exc.response:
            print(exc.response.text)
        return None


async def send_message(client: httpx.AsyncClient, guest_id: str, content: str) -> dict[str, Any] | None:
    payload = {
        "guest_id": guest_id,
        "org_id": ORG_ID,
        "content": content,
    }
    try:
        request_started = time.perf_counter()
        request_started_epoch = time.time()
        full_text_parts: list[str] = []
        stream_done = False
        stream_error = None
        done_payload: dict[str, Any] = {}
        stream_content_events = 0
        first_content_latency_ms: float | None = None
        stream_debounced = False

        async with client.stream("POST", f"{BASE_URL}/message-stream", json=payload) as response:
            response.raise_for_status()
            status_code = response.status_code
            if STREAM_DEBUG:
                print(f"🔌 API called: POST {BASE_URL}/message-stream -> {status_code}")
            async for line in response.aiter_lines():
                if not line or not line.startswith("data: "):
                    continue
                raw = line[6:].strip()
                if not raw:
                    continue
                try:
                    event = json.loads(raw)
                except json.JSONDecodeError:
                    continue

                event_type = event.get("type")
                if event_type == "content":
                    text = event.get("text", "")
                    stream_content_events += 1
                    if first_content_latency_ms is None:
                        first_content_latency_ms = (time.perf_counter() - request_started) * 1000
                        if STREAM_DEBUG:
                            print(
                                "   ↳ first content event at "
                                f"{first_content_latency_ms:.1f} ms"
                            )
                    if text:
                        full_text_parts.append(text)
                elif event_type == "error":
                    stream_error = event.get("text") or "Unknown SSE error"
                elif event_type == "debounced":
                    stream_debounced = True
                elif event_type == "done":
                    stream_done = True
                    done_payload = event

        if stream_debounced and not full_text_parts:
            if STREAM_DEBUG:
                print("   ↳ debounced=true, polling /history for final AI response...")
            history_ai_msg = await _wait_ai_reply_from_history(client, guest_id, request_started_epoch)
            if history_ai_msg:
                hist_text = (history_ai_msg.get("content") or "").strip()
                if hist_text:
                    full_text_parts.append(hist_text)
                    stream_content_events = max(stream_content_events, 1)
                    if STREAM_DEBUG:
                        print("   ↳ recovered AI response from history after debounce")
            else:
                stream_error = stream_error or (
                    "Debounced stream but no AI response found in history before timeout."
                )

        total_elapsed_ms = (time.perf_counter() - request_started) * 1000
        if STREAM_DEBUG:
            print(
                "   ↳ stream summary:"
                f" content_events={stream_content_events},"
                f" debounced={stream_debounced},"
                f" done={stream_done},"
                f" elapsed={total_elapsed_ms:.1f} ms"
            )

        return {
            "message": {"content": "".join(full_text_parts).strip()},
            "rag_products_count": 0,
            "tools_called": [],
            "stream_done": stream_done,
            "stream_error": stream_error,
            "stream_done_payload": done_payload,
            "stream_content_events": stream_content_events,
            "first_content_latency_ms": first_content_latency_ms,
            "total_elapsed_ms": total_elapsed_ms,
            "stream_debounced": stream_debounced,
        }
    except Exception as exc:
        print(f"❌ Lỗi gửi tin nhắn: {exc}")
        if hasattr(exc, "response") and exc.response:
            print(exc.response.text)
        return None


async def run_scenario(
    client: httpx.AsyncClient, scenario: dict[str, Any], index: int
) -> tuple[int, int, dict[str, Any]]:
    guest_id = str(uuid.uuid4())
    title = scenario["name"]
    turns = scenario["turns"]
    passed_turns = 0
    total_turns = len(turns)
    scenario_report: dict[str, Any] = {
        "name": title,
        "index": index,
        "passed_turns": 0,
        "total_turns": total_turns,
        "turns": [],
    }

    print(f"\n{'=' * 80}")
    print(f"SCENARIO {index}: {title}")
    print(f"Guest ID: {guest_id}")
    print(f"{'=' * 80}")

    start_data = await start_conversation(client, guest_id)
    if not start_data:
        print("⛔ Bỏ qua scenario vì không khởi tạo được conversation.")
        return 0, total_turns, scenario_report

    conversation_id = start_data.get("conversation_id")
    print(f"✅ Conversation ID: {conversation_id}")
    greeting = start_data.get("greeting_message")
    if greeting:
        print(f"🤖 Greeting: {_trim_text(greeting)}")

    for turn_idx, turn in enumerate(turns, start=1):
        user_text = turn["user"]
        expect = turn.get("expect", {})

        print(f"\n[{title}] Turn {turn_idx}/{len(turns)}")
        print(f"👤 User: {user_text}")
        print("⏳ Bot đang trả lời...")

        msg_data = await send_message(client, guest_id, user_text)
        if not msg_data:
            print("⚠️ Turn thất bại, tiếp tục turn kế tiếp.")
            scenario_report["turns"].append(
                {
                    "turn_index": turn_idx,
                    "user_text": user_text,
                    "bot_text": "",
                    "expect": expect,
                    "failures": ["Request failed: no response payload."],
                    "stream_content_events": 0,
                    "first_content_latency_ms": None,
                    "total_elapsed_ms": None,
                    "stream_done": False,
                    "stream_error": "request_failed",
                }
            )
            await asyncio.sleep(TURN_DELAY_SECONDS)
            continue

        bot_message = msg_data.get("message", {}).get("content", "")
        rag_count = msg_data.get("rag_products_count", 0)
        tools_called = msg_data.get("tools_called") or []
        metadata = msg_data.get("message", {}).get("metadata") or {}
        timing = metadata.get("timing_ms") or {}
        stream_events = msg_data.get("stream_content_events", 0)
        first_latency = msg_data.get("first_content_latency_ms")
        total_elapsed = msg_data.get("total_elapsed_ms")

        if SHOW_FULL_BOT_MESSAGE:
            print(f"🤖 Bot: {bot_message}")
        else:
            print(f"🤖 Bot: {_trim_text(bot_message, max_len=380)}")
        print(f"📊 RAG products: {rag_count}")
        if tools_called:
            print(f"🛠️ Tools: {', '.join(tools_called)}")
        if timing:
            total_ms = timing.get("total_ms")
            if total_ms is not None:
                print(f"⏱️ Latency total_ms: {total_ms}")
        print(f"🌊 SSE events: {stream_events}")
        if first_latency is not None:
            print(f"⏱️ First chunk latency: {first_latency:.1f} ms")
        if total_elapsed is not None:
            print(f"⏱️ Stream elapsed: {total_elapsed:.1f} ms")

        failures = _evaluate_turn(user_text, msg_data, expect)
        if failures:
            print("❌ EXPECTATION FAILED")
            for issue in failures:
                print(f"   - {issue}")
        else:
            passed_turns += 1
            print("✅ EXPECTATION PASSED")

        scenario_report["turns"].append(
            {
                "turn_index": turn_idx,
                "user_text": user_text,
                "bot_text": bot_message,
                "expect": expect,
                "failures": failures,
                "stream_content_events": stream_events,
                "first_content_latency_ms": first_latency,
                "total_elapsed_ms": total_elapsed,
                "stream_done": msg_data.get("stream_done"),
                "stream_error": msg_data.get("stream_error"),
            }
        )

        # Hard gate: only proceed to next request when current stream is fully completed.
        if not msg_data.get("stream_done"):
            print("⛔ Stream chưa hoàn tất (thiếu done). Dừng scenario để tránh request chồng chéo.")
            break

        await asyncio.sleep(TURN_DELAY_SECONDS)

    print(f"\n📌 Scenario result: {passed_turns}/{total_turns} turn(s) passed.")
    scenario_report["passed_turns"] = passed_turns
    return passed_turns, total_turns, scenario_report


async def run_test() -> None:
    print(f"--- BẮT ĐẦU TEST CHATBOT CHO TENANT: {ORG_ID} ---")
    print("Flow: /chat/start -> /chat/message-stream (SSE, same as widget)")
    print(f"Tổng số scenario: {len(SCENARIOS)}")
    print(f"Strict mode: {STRICT_MODE}")
    print(f"Show full bot message: {SHOW_FULL_BOT_MESSAGE}")
    print(f"Stream debug: {STREAM_DEBUG}")
    print(f"Require multi chunk: {REQUIRE_MULTI_CHUNK}")
    print(f"Debounce wait timeout: {DEBOUNCE_WAIT_TIMEOUT_SECONDS}s")
    print(f"Debounce poll interval: {DEBOUNCE_POLL_INTERVAL_SECONDS}s")

    passed = 0
    total = 0
    scenario_reports: list[dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        for scenario_index, scenario in enumerate(SCENARIOS, start=1):
            scenario_passed, scenario_total, scenario_report = await run_scenario(
                client, scenario, scenario_index
            )
            passed += scenario_passed
            total += scenario_total
            scenario_reports.append(scenario_report)

    failed = total - passed
    ratio = (passed / total * 100) if total else 0.0
    print("\n--- KẾT QUẢ TỔNG ---")
    print(f"Passed turns: {passed}")
    print(f"Failed turns: {failed}")
    print(f"Total turns:  {total}")
    print(f"Pass rate:    {ratio:.2f}%")

    report_payload = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "org_id": ORG_ID,
        "total": total,
        "passed": passed,
        "failed": failed,
        "pass_rate": ratio,
        "scenarios": scenario_reports,
    }
    _render_html_report(report_payload, HTML_REPORT_PATH)
    print(f"📝 HTML report saved: {report_payload.get('html_output_path', HTML_REPORT_PATH)}")

    if STRICT_MODE and failed > 0:
        print("⛔ Strict mode enabled: exit code = 1")
        sys.exit(1)

    print("\n--- HOÀN THÀNH TEST SCENARIO-BASED ---")


if __name__ == "__main__":
    asyncio.run(run_test())
