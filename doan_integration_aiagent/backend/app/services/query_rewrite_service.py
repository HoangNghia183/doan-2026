"""Query Rewrite Service — Conversation-Aware Query Reformulation

Rewrites the latest user query using recent conversation history so that
the resulting query is self-contained and suitable for vector search.

Academic reference: Query Reformulation for RAG (2023-2024 literature).
"""
from __future__ import annotations

import logging
from typing import Dict, List, Optional

from app.services.llm_router import llm_router

logger = logging.getLogger(__name__)

_REWRITE_PROMPT = """Given the conversation history below, rewrite the LATEST user query so it is completely self-contained.
The rewritten query must include all necessary context (product names, topics, etc.) from earlier messages.
If the latest query is already self-contained, return it unchanged.
Return ONLY the rewritten query — no explanation, no quotes, no prefix.

### Conversation history (most recent last):
{history_block}

### Latest user query:
{query}

### Rewritten query:"""

_SELF_CONTAINED_THRESHOLD = 20  # word count above which we assume query is self-contained

_SKIP_INTENTS = frozenset({"greeting", "escalate", "contact_request", "contact_collection"})


async def rewrite_query(
    message: str,
    history: List[Dict[str, str]],
    api_key: str,
    provider: str,
    model_name: Optional[str] = None,
    base_url: Optional[str] = None,
) -> str:
    """Rewrite *message* using recent *history* to make it self-contained.

    Returns the rewritten query, or the original message on any failure.
    """
    if not history:
        return message

    if len(message.split()) > _SELF_CONTAINED_THRESHOLD:
        return message

    recent = history[-6:]
    history_lines = []
    for turn in recent:
        role = turn.get("role", "user")
        content = turn.get("content", "")
        if content:
            label = "User" if role == "user" else "Assistant"
            history_lines.append(f"{label}: {content[:200]}")

    if not history_lines:
        return message

    history_block = "\n".join(history_lines)
    prompt = _REWRITE_PROMPT.format(history_block=history_block, query=message)

    try:
        response = await llm_router.generate(
            model=model_name or "gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            api_key=api_key,
            temperature=0,
            max_tokens=120,
            provider=provider,
            base_url=base_url,
        )
        rewritten = response.content.strip().strip('"').strip("'")
        if not rewritten:
            return message
        return rewritten
    except Exception as exc:
        logger.warning("Query rewrite failed, using original query: %s", exc)
        return message


def should_rewrite(intent: str, history_len: int) -> bool:
    """Decide whether rewriting is worthwhile for the given intent/history."""
    if intent in _SKIP_INTENTS:
        return False
    if history_len == 0:
        return False
    return True
