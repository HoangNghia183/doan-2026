from __future__ import annotations

import inspect
import json
import logging
import re
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from app.services.llm_router import llm_router

logger = logging.getLogger(__name__)


ToolRegistry = Mapping[str, Dict[str, Any]]


def _strip_json_fence(raw: str) -> str:
    text = (raw or "").strip()
    if text.startswith("```"):
        m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
        if m:
            return m.group(1).strip()
    m = re.search(r"\{[\s\S]*\}", text)
    if m:
        return m.group(0).strip()
    return text


def _build_registry_prompt(tool_registry: ToolRegistry) -> str:
    lines: List[str] = []
    for name, meta in tool_registry.items():
        params = meta.get("parameters") or {}
        required = meta.get("required") or []
        lines.append(f"- {name}: {meta.get('description', '')}".strip())
        if params:
            lines.append(f"  params: {json.dumps(params, ensure_ascii=False)}")
        if required:
            lines.append(f"  required: {json.dumps(required, ensure_ascii=False)}")
    return "\n".join(lines)


def _build_compact_tool_planner_prompt(tool_registry: ToolRegistry) -> str:
    """
    One line per tool (name + truncated description).
    Omit full param schemas — avoids huge prompts and truncation of the JSON reply.
    """
    lines: List[str] = []
    for name, meta in tool_registry.items():
        desc = (meta.get("description") or "").replace("\n", " ").strip()
        if len(desc) > 260:
            desc = desc[:257].rstrip() + "..."
        lines.append(f"- {name}: {desc}")
    return "\n".join(lines)


def _try_parse_tools_array(raw: Optional[str]) -> Optional[List[Dict[str, Any]]]:
    """Parse LLM reply into validated tool-call list; None if parse/format invalid."""
    text = _strip_json_fence((raw or "").strip())
    if not text:
        return None
    decoder = json.JSONDecoder()
    data: Any = None
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        for idx, char in enumerate(text):
            if char != "{":
                continue
            try:
                parsed, _ = decoder.raw_decode(text[idx:])
                if isinstance(parsed, dict):
                    data = parsed
                    break
            except json.JSONDecodeError:
                continue
        if not isinstance(data, dict):
            return None
    if not isinstance(data, dict):
        return None
    tools_any = data.get("tools")
    if tools_any is None:
        return []
    if not isinstance(tools_any, list):
        return None
    cleaned: List[Dict[str, Any]] = []
    for t in tools_any:
        if isinstance(t, dict) and isinstance(t.get("name"), str) and str(t["name"]).strip():
            cleaned.append({"name": str(t["name"]).strip(), "params": t.get("params") if isinstance(t.get("params"), dict) else {}})
        elif isinstance(t, dict):
            continue
    return cleaned


async def decide_tools_with_llm(
    *,
    message: str,
    tool_registry: ToolRegistry,
    chat_key: Any,
    provider: str,
    decision_instruction: Optional[str] = None,
    max_tokens: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """
    Unified tool planner:
    - Ask LLM to return JSON {tools:[{name, params}]}
    - Validate shape; unknown tools are filtered by executor
    """
    if not tool_registry:
        return []

    instruction = (decision_instruction or "").strip()
    tool_lines = _build_compact_tool_planner_prompt(tool_registry)
    prompt = (
        "Dựa vào tin nhắn sau, quyết định tool nào cần gọi.\n"
        "Chỉ trả về một đối tượng JSON hợp lệ duy nhất, không markdown, không text thêm.\n"
        'Dùng params={{}} khi không cần tham số.\n\n'
        f"Tin nhắn: {message}\n\n"
        "Tools có sẵn (tên và mô tả ngắn):\n"
        f"{tool_lines}\n\n"
        "JSON bắt buộc (tối giản một dòng được):\n"
        '{"tools":[{"name":"<tên_tool>","params":{}}]}\n'
        'Nếu không cần tool: {"tools":[]}\n'
    )
    if instruction:
        prompt += f"\nRàng buộc bổ sung:\n{instruction}\n"

    # Planner output must stay small, but caps from some gateways caused truncated JSON —
    # try a generous budget, then escalate if truncated or unparsable.
    budgets = [2048]
    explicit = max_tokens if max_tokens is not None else None
    if explicit is not None:
        budgets = [explicit, max(explicit * 2, 4096)]
    else:
        budgets = [2048, 4096]

    messages = [
        {
            "role": "system",
            "content": "You output JSON only for tool planning. Never wrap in code fences.",
        },
        {"role": "user", "content": prompt},
    ]

    try:
        for attempt, mt in enumerate(budgets):
            resp = await llm_router.chat_completion(
                provider=provider,
                api_key=chat_key.key_plain,
                model=chat_key.model_name or "gpt-4o-mini",
                base_url=getattr(chat_key, "base_url", None),
                messages=messages,
                temperature=0.0,
                max_tokens=mt,
            )
            content = getattr(resp, "content", None) or ""
            fr = None
            if getattr(resp, "metadata", None):
                fr = resp.metadata.get("finish_reason")

            parsed = _try_parse_tools_array(content)
            if parsed is not None:
                return parsed

            if fr == "length" and attempt + 1 < len(budgets):
                logger.info(
                    "decide_tools_with_llm: retry with higher max_tokens (%s → %s)",
                    mt,
                    budgets[attempt + 1],
                )
                continue
            if parsed is None and attempt + 1 < len(budgets):
                logger.info("decide_tools_with_llm: parse failed; retry higher max_tokens")
                continue

            logger.warning(
                "decide_tools_with_llm: unparsable after max_tokens=%s finish_reason=%s preview=%s",
                mt,
                fr,
                (content[:200] + "...") if len(content) > 200 else content,
            )
    except Exception as exc:  # noqa: BLE001
        logger.warning("decide_tools_with_llm failed: %s", exc)
    return []


def _filter_kwargs_for_fn(fn: Any, kwargs: Dict[str, Any]) -> Dict[str, Any]:
    sig = inspect.signature(fn)
    accepted = set(sig.parameters.keys())
    return {k: v for k, v in kwargs.items() if k in accepted}


async def execute_tool_calls(
    *,
    tool_calls: Sequence[Dict[str, Any]],
    tool_registry: ToolRegistry,
    shared_kwargs: Dict[str, Any],
) -> Tuple[List[Dict[str, Any]], List[str], List[Dict[str, Any]]]:
    """
    Execute tool calls with unified contract.

    Returns:
      - executed_results: [{tool, result}]
      - context_parts: ["[tool]\\n{...json...}", ...]
      - rejected_calls: [{name, reason}, ...]
    """
    executed_results: List[Dict[str, Any]] = []
    context_parts: List[str] = []
    rejected: List[Dict[str, Any]] = []

    for call in tool_calls:
        tool_name = str(call.get("name", "")).strip()
        params = call.get("params") if isinstance(call.get("params"), dict) else {}
        if not tool_name:
            rejected.append({"name": "", "reason": "missing_tool_name"})
            continue
        if tool_name not in tool_registry:
            rejected.append({"name": tool_name, "reason": "unknown_tool"})
            continue

        tool_def = tool_registry[tool_name]
        fn = tool_def["fn"]
        call_kwargs = {**params, **shared_kwargs}
        call_kwargs = _filter_kwargs_for_fn(fn, call_kwargs)

        try:
            result = await fn(**call_kwargs)
            executed_results.append({"tool": tool_name, "result": result})
            context_parts.append(f"[{tool_name}]\n{json.dumps(result, ensure_ascii=False, indent=2)}")
        except Exception as exc:  # noqa: BLE001
            logger.error("tool execution failed (%s): %s", tool_name, exc)
            context_parts.append(f"[{tool_name}]\nLỗi: {exc}")
            rejected.append({"name": tool_name, "reason": "execution_error"})

    return executed_results, context_parts, rejected
