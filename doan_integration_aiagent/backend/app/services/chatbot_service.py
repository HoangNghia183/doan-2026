"""Chatbot Service - Core chatbot engine with RAG"""
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any, AsyncIterator, Dict, Optional, List, Tuple, Union
from dataclasses import dataclass, field
import uuid
import re as _re_mod
import asyncio
from time import perf_counter

from app.services.conversation_service import ConversationService
from app.services.storefront_advice import (
    SCOPE_REPLY, catalog_reply, has_shop_context, public_commerce_context, scope_clauses, storefront_quick_reply,
)
from app.services.prompt_service import PromptTemplateService
from app.services.rag_engine import RAGEngine
from app.services.llm_router import llm_router, LLMResponse
from app.services.api_key_service import ApiKeyService
from app.services.api_usage_service import ApiUsageService
from app.services.log_service import LogService
from app.services.embedding import EmbeddingService
from app.services.language_service import build_language_context
from app.services.config_service import ConfigService
from app.services.query_rewrite_service import rewrite_query, should_rewrite
from app.services.tool_runtime import execute_tool_calls
from app.core.redis import get_redis
from app.models import Organization
from app.models.message import MessageSender
from app.models.api_usage import AIProvider
from sqlalchemy import select, func

# Phrases that signal the customer wants to close/rate the conversation
CSAT_TRIGGER_PHRASES = [
    r"\bcảm ơn\b", r"\bthank\b", r"\bthanks\b",
    r"\bbye\b", r"\btạm biệt\b", r"\bchào\b",
    r"\bok rồi\b", r"\bok roi\b", r"\bxong rồi\b", r"\bdone\b",
    r"\bnhận được rồi\b", r"\bhiểu rồi\b",
]
_CSAT_RE = _re_mod.compile("|".join(CSAT_TRIGGER_PHRASES), _re_mod.IGNORECASE)

# Pattern in LLM response that requests explicit human handoff
_HANDOFF_RE = _re_mod.compile(r"\[HANDOFF\]", _re_mod.IGNORECASE)

# Tool prompt: rich product JSON (fields = dynamic attrs e.g. review/rating) vs token budget
_MAX_PROMPT_TOOL_PRODUCTS = 4
_MAX_PROMPT_PRODUCT_DESC_CHARS = 350
_MAX_PROMPT_VARIANTS_PER_PRODUCT = 6
_MAX_PROMPT_IMAGES_PER_PRODUCT = 4
_MAX_SYSTEM_PROMPT_CHARS = 6000
_MAX_HISTORY_MESSAGE_CHARS = 280


def _max_price_from_product(p: Dict[str, Any]) -> Optional[float]:
    mp = p.get("max_price")
    if mp is not None:
        try:
            return float(mp)
        except (TypeError, ValueError):
            pass
    prices: List[float] = []
    for v in (p.get("variants") or []):
        pr = v.get("price")
        if pr is not None:
            try:
                prices.append(float(pr))
            except (TypeError, ValueError):
                pass
    return max(prices) if prices else None


def _product_dict_for_tool_prompt(p: Dict[str, Any]) -> Dict[str, Any]:
    """Build a structured product blob for the LLM: keeps fields, variants, images, price."""
    desc = (p.get("description") or "").strip()
    if len(desc) > _MAX_PROMPT_PRODUCT_DESC_CHARS:
        desc = desc[:_MAX_PROMPT_PRODUCT_DESC_CHARS] + "…"
    return {
        "id": p.get("id"),
        "name": p.get("name"),
        "description": desc or None,
        "base_price": p.get("base_price"),
        "max_price": _max_price_from_product(p),
        "average_rating": p.get("average_rating"),
        "variants": (p.get("variants") or [])[:_MAX_PROMPT_VARIANTS_PER_PRODUCT],
        "stock_summary": p.get("stock_summary"),
        "score": p.get("score"),
        "fields": p.get("fields") or {},
        "images": (p.get("images") or [])[:_MAX_PROMPT_IMAGES_PER_PRODUCT],
        "exact_match": p.get("exact_match"),
        "is_active": p.get("is_active"),
    }


class ChatbotConfig:
    """Chatbot configuration"""
    
    # Confidence thresholds
    MIN_CONFIDENCE_THRESHOLD = 0.6  # Below this, escalate to staff
    HIGH_CONFIDENCE_THRESHOLD = 0.85
    
    # Context window
    MAX_CONVERSATION_HISTORY = 6  # Messages to include
    MAX_CONTEXT_TOKENS = 3000  # Approximate token limit for context
    PRODUCT_COUNT_CACHE_TTL_SEC = 60
    
    # RAG settings
    RAG_TOP_K_PRODUCTS = 5
    RAG_SIMILARITY_THRESHOLD = 0.7
    RAG_TOP_K_KB = 3
    
    # Model fallback order
    MODEL_FALLBACK = [
        "gpt-4o-mini",
        "gemini-1.5-flash",
        "deepseek-chat",
    ]


class ChatbotResponse:
    """Chatbot response"""
    
    def __init__(
        self,
        content: str,
        confidence: float,
        model_used: str,
        tokens_input: int,
        tokens_output: int,
        cost_usd: float,
        rag_products: List = None,
        should_escalate: bool = False,
        escalated: bool = False,
        tools_called: Optional[List[Dict[str, Any]]] = None,
    ):
        self.content = content
        self.confidence = confidence
        self.model_used = model_used
        self.tokens_input = tokens_input
        self.tokens_output = tokens_output
        self.cost_usd = cost_usd
        self.rag_products = rag_products or []
        self.should_escalate = should_escalate
        self.escalated = escalated
        self.tools_called = tools_called or []


@dataclass
class PreparedChatContext:
    """Pipeline state after intent/RAG/tools/prompt; ready for LLM generate or stream."""

    organization_id: uuid.UUID
    org: Organization
    conversation_id: uuid.UUID
    conv_row: Any
    history: List
    message_content: str
    detected_lang: str
    lang_instruction: str
    intent_result: Any
    matched_assistant: Any
    query_embedding: Optional[List[float]]
    rewritten_query: Optional[str]
    total_product_count: int
    rag_context: Dict[str, Any]
    tools_called: List[Dict[str, Any]]
    prompt_messages: List[Dict[str, str]]
    log_service: Any
    chat_keys: List[Any]
    perf: Dict[str, float]
    t0: float
    # Prompt tracking - which templates were applied and why
    match_info: Dict[str, Any] = field(default_factory=dict)


class ChatbotService:
    """Main chatbot service"""

    @staticmethod
    def _extract_requested_top_k(message: str, default: int = 8, minimum: int = 1, maximum: int = 20) -> int:
        """
        Extract requested product count from Vietnamese queries.
        Examples:
        - "10 sản phẩm giá cao nhất"
        - "top 15 sản phẩm"
        """
        text = (message or "").lower()
        patterns = (
            r"\btop\s*(\d{1,2})\b",
            r"\b(\d{1,2})\s*(?:sản phẩm|san pham|sp)\b",
        )
        for pattern in patterns:
            m = _re_mod.search(pattern, text, _re_mod.IGNORECASE)
            if not m:
                continue
            try:
                num = int(m.group(1))
                return min(max(num, minimum), maximum)
            except (TypeError, ValueError):
                continue
        return min(max(default, minimum), maximum)

    @staticmethod
    def _message_has_product_lookup_signals(message: str) -> bool:
        """Return True only when message likely needs product catalog lookup."""
        msg = (message or "").lower()
        product_signals = (
            "sản phẩm", "san pham", "mẫu", "mau", "model", "sku", "mã",
            "còn hàng", "con hang", "giá", "bao nhiêu", "size", "màu",
            "áo", "ao", "quần", "quan", "váy", "vay", "giày", "giay",
            "túi", "tui", "điện thoại", "dien thoai", "laptop",
        )
        return any(k in msg for k in product_signals)

    @staticmethod
    def _extract_product_group_for_count(message: str) -> Optional[str]:
        """
        Extract optional product group/category from count queries, e.g.
        - "sản phẩm đồ gỗ có bao nhiêu sản phẩm"
        - "bao nhiêu sản phẩm đồ gỗ"
        """
        text = (message or "").strip()
        if not text:
            return None
        low = text.lower()

        if "đồ gỗ" in low or "do go" in low:
            return "đồ gỗ"

        patterns = (
            r"(?:sản phẩm|san pham)\s+(.+?)\s+(?:có bao nhiêu|co bao nhieu|bao nhiêu|bao nhieu)",
            r"(?:bao nhiêu|bao nhieu|co bao nhieu)\s+(?:sản phẩm|san pham)\s+(.+)",
            r"(?:nhóm|nhom|danh mục|danh muc)\s+(.+?)\s*(?:có bao nhiêu|co bao nhieu|bao nhiêu|bao nhieu)?$",
        )
        for p in patterns:
            m = _re_mod.search(p, low, _re_mod.IGNORECASE)
            if not m:
                continue
            group = (m.group(1) or "").strip(" .,:;!?-")
            if group:
                return group
        return None
    
    @staticmethod
    async def prepare_customer_chat(
        db: AsyncSession,
        organization_id: uuid.UUID,
        conversation_id: uuid.UUID,
        message_content: str,
    ) -> Union[ChatbotResponse, PreparedChatContext]:
        """
        Intent, RAG, tools, prompt build. Returns contact early reply or PreparedChatContext for LLM.
        """
        t0 = perf_counter()

        async def reply_directly(content, source):
            await ConversationService.add_message(
                db=db, conversation_id=conversation_id, sender=MessageSender.AI,
                content=content, model_used=source, confidence=1.0, metadata={
                    "type": source,
                    "timing_ms": {"total_ms": round((perf_counter() - t0) * 1000, 2)},
                },
            )
            await db.commit()
            return ChatbotResponse(content=content, confidence=1.0, model_used=source,
                                   tokens_input=0, tokens_output=0, cost_usd=0)

        # Get organization
        org = await db.get(Organization, organization_id)
        if not org:
            raise ValueError("Organization not found")

        quick_reply = storefront_quick_reply(message_content, follows_store_question=True)
        if quick_reply:
            return await reply_directly(*quick_reply)
        
        print(f"\n{'='*60}")
        print(f"🤖 [ChatbotService] Bắt đầu xử lý tin nhắn")
        print(f"   Organization: {org.name}")
        print(f"   Conversation: {conversation_id}")
        print(f"   Message: {message_content[:50]}...")
        print(f"{'='*60}")
        perf: Dict[str, float] = {}

        def _mark(stage_name: str, started_at: float) -> None:
            perf[stage_name] = round((perf_counter() - started_at) * 1000, 2)
        
        # Initialize logger
        log_service = LogService(db, organization_id)
        
        # 1. Get conversation + history
        history = await ConversationService.get_conversation_messages(db, conversation_id)
        print(f"📜 [Step 1] Lấy history: {len(history)} messages")

        # Load conversation row for language / fallback-counter tracking
        from app.models.conversation import Conversation
        conv_row = await db.get(Conversation, conversation_id)

        # Language detection (reuse stored lang when available to save compute)
        stored_lang = conv_row.detected_language if conv_row else None
        detected_lang, lang_instruction = build_language_context(message_content, stored_lang)
        if conv_row and conv_row.detected_language != detected_lang:
            conv_row.detected_language = detected_lang
            db.add(conv_row)
        print(f"🌐 [Step 1.1] Detected language: {detected_lang}")

        previous_ai = next((msg for msg in reversed(history) if msg.sender == MessageSender.AI), None)
        quick_reply = storefront_quick_reply(
            message_content, follows_store_question=bool(previous_ai and "?" in (previous_ai.content or "")),
        )
        if quick_reply:
            return await reply_directly(*quick_reply)

        message_content = scope_clauses(message_content)
        if not message_content:
            return await reply_directly(SCOPE_REPLY, "storefront_scope")
        from app.services.catalog_search import search_catalog

        catalog = await search_catalog(db, org, message_content)
        if catalog:
            return await reply_directly(catalog["content"], catalog["method"])
        recommendation = await catalog_reply(db, organization_id, message_content)
        if recommendation:
            return await reply_directly(recommendation, "catalog_budget")

        # 2. Get embedding key and retrieve RAG context
        print(f"\n🔑 [Step 2] Lấy Embedding Key...")
        embedding_key = await ApiKeyService.get_primary_embedding_key(
            db=db,
            organization_id=organization_id,
            decrypt=True,
        )
        
        if not embedding_key:
            print(f"   ⚠️ Không có primary embedding key, thử fallback...")
            # Fallback: get first available key
            embedding_keys = await ApiKeyService.get_embedding_keys_by_priority(
                db=db,
                organization_id=organization_id,
                decrypt=True,
            )
            embedding_key = embedding_keys[0] if embedding_keys else None
        
        if embedding_key:
            print(f"   ✅ Sử dụng key: {embedding_key.display_name} ({embedding_key.provider})")
        else:
            print(f"   ❌ Không tìm thấy embedding key!")
        
        rag_context = {"products": [], "products_formatted": "", "kb_documents": [], "kb_formatted": ""}
        tools_called: List[Dict[str, Any]] = []
        embedding_service = None  # Initialize outside try block
        
        # Create embedding service first (needed for both intent and RAG)
        if embedding_key:
            try:
                provider = embedding_key.provider.value if hasattr(embedding_key.provider, 'value') else str(embedding_key.provider)
                print(f"\n🔍 [Step 2.1] Tạo EmbeddingService: {provider}")
                embedding_service = EmbeddingService(
                    provider=provider,
                    api_key=embedding_key.key_plain,
                    base_url=embedding_key.base_url,
                    model_name=embedding_key.model_name,
                )
            except Exception as e:
                print(f"   ❌ Lỗi tạo embedding service: {str(e)}")
                embedding_service = None
        
        # 2.2 Hybrid Intent Detection (single chat_keys fetch for whole pipeline)
        # Flow: regex → prompt semantic match → LLM fallback
        print(f"\n🎯 [Step 2.2] Hybrid Intent Detection...")
        t_intent = perf_counter()
        from app.services.intent_service import intent_service, IntentResult
        chat_keys = await ApiKeyService.get_chat_keys_by_priority(
            db=db,
            organization_id=organization_id,
            decrypt=True,
        )
        chat_key_for_intent = chat_keys[0] if chat_keys else None
        query_embedding: Optional[List[float]] = None

        # Step 1: Quick regex check (instant, free)
        intent_result = intent_service.quick_intent_check(message_content)
        matched_assistant = None
        
        if intent_result:
            print(f"   ⚡ Regex intent: {intent_result.intent} (confidence: {intent_result.confidence})")
        else:
            # Step 2: Try prompt semantic search - use matched prompt's category
            if embedding_service:
                try:
                    embeddings = await embedding_service.generate_embeddings_batch([message_content])
                    if embeddings:
                        query_embedding = embeddings[0]
                        
                        # Search for matching assistant prompts
                        assistant_prompts = await PromptTemplateService.find_relevant_prompts(
                            db=db,
                            organization_id=organization_id,
                            query_embedding=query_embedding,
                            type="assistant",
                            limit=1,
                        )
                        
                        if assistant_prompts:
                            matched_assistant = assistant_prompts[0]
                            intent_result = intent_service.from_matched_prompt(matched_assistant)
                            print(f"   🎯 Prompt match: '{matched_assistant.name}' → intent: {intent_result.intent}")
                except Exception as e:
                    print(f"   ⚠️ Prompt match error: {e}")
            
            # Step 3: LLM fallback for truly ambiguous cases
            if not intent_result:
                if chat_key_for_intent:
                    try:
                        intent_provider = (
                            chat_key_for_intent.provider.value
                            if hasattr(chat_key_for_intent.provider, "value")
                            else str(chat_key_for_intent.provider)
                        )
                        intent_result = await intent_service.detect_with_llm(
                            message=message_content,
                            api_key=chat_key_for_intent.key_plain,
                            provider=intent_provider,
                            model_name=chat_key_for_intent.model_name,
                            base_url=chat_key_for_intent.base_url,
                        )
                        print(f"   🤖 LLM fallback: {intent_result.intent} (confidence: {intent_result.confidence})")
                    except Exception as intent_err:
                        print(f"   ⚠️ LLM intent error (using general fallback): {intent_err}")
                        intent_result = IntentResult(
                            intent="general",
                            needs_products=True,
                            needs_knowledge_base=True,
                            confidence=0.3,
                            source="llm_fallback",
                        )
                else:
                    # Ultimate fallback
                    intent_result = IntentResult(
                        intent="general",
                        needs_products=True,
                        needs_knowledge_base=True,
                        confidence=0.3,
                        source="fallback",
                    )
                    print(f"   ⚠️ Ultimate fallback (no keys available)")
        
        print(f"   📋 Intent: {intent_result.intent} | products: {intent_result.needs_products} | kb: {intent_result.needs_knowledge_base}")
        _mark("intent_ms", t_intent)

        if intent_result.intent in ("order_query", "order_tracking"):
            return await reply_directly(
                "Vui lòng đăng nhập trên cửa hàng để xem đơn của bạn. Nếu cần thêm trợ giúp, bạn có thể gặp nhân viên.",
                "storefront_checkout",
            )

        if embedding_service and matched_assistant is None and query_embedding is None:
            try:
                emb = await embedding_service.generate_embeddings_batch([message_content])
                query_embedding = emb[0] if emb else None
            except Exception as emb_err:
                print(f"   ⚠️ Embedding for assistant prompt: {emb_err}")

        # 2.2b Contact-confirm guard now respects detected intent/policy.
        if conv_row:
            from app.services.contact_confirmation_service import handle_contact_confirmation_message

            early_reply = await handle_contact_confirmation_message(
                db=db,
                organization_id=organization_id,
                conversation=conv_row,
                message_content=message_content,
                history=history,
                detected_language=detected_lang,
                intent_hint=intent_result.intent,
            )
            if early_reply:
                await ConversationService.add_message(
                    db=db,
                    conversation_id=conversation_id,
                    sender=MessageSender.AI,
                    content=early_reply,
                    metadata={"contact_confirmation": True},
                    confidence=1.0,
                    model_used="contact_confirmation",
                    tokens_input=0,
                    tokens_output=0,
                )
                await db.commit()
                return ChatbotResponse(
                    content=early_reply,
                    confidence=1.0,
                    model_used="contact_confirmation",
                    tokens_input=0,
                    tokens_output=0,
                    cost_usd=0.0,
                )
        
        if intent_result.intent == "out_of_scope" or (
            intent_result.intent == "general" and intent_result.source != "regex"
            and not await has_shop_context(db, organization_id, message_content, history)
        ):
            return await reply_directly(SCOPE_REPLY, "storefront_scope")

        # 2.3 + 2.4 Run independent I/O in parallel:
        # - Query rewrite (LLM)
        # - Product count (DB, lightweight COUNT(*))
        t_rewrite_count = perf_counter()
        # Keep the original user query end-to-end (no rewrite) to avoid
        # truncation/regression in product lookup.
        should_do_rewrite = False
        rewrite_task = None

        if should_do_rewrite and chat_key_for_intent:
            print(f"\n🔄 [Step 2.3] Query Rewriting...")
            history_for_rewrite = [
                {"role": "assistant" if msg.sender == MessageSender.AI else "user", "content": msg.content}
                for msg in history[-6:]
            ]
            rewrite_task = rewrite_query(
                message=message_content,
                history=history_for_rewrite,
                api_key=chat_key_for_intent.key_plain,
                provider=(
                    chat_key_for_intent.provider.value
                    if hasattr(chat_key_for_intent.provider, "value")
                    else str(chat_key_for_intent.provider)
                ),
                model_name=chat_key_for_intent.model_name,
                base_url=chat_key_for_intent.base_url,
            )
        elif should_do_rewrite:
            print(f"   ⚠️ No chat key, skipping rewrite")
        else:
            print("\n⏭️ [Step 2.3] Skipping Query Rewrite (use original full query)")

        total_product_count = 0
        rewritten_query = None
        from app.models import Product
        product_count_cache_key = f"chat:org:{organization_id}:product_count"
        product_count_cache_hit = False
        redis_client = None
        try:
            redis_client = await get_redis()
            cached_count_raw = await redis_client.get(product_count_cache_key)
            if cached_count_raw is not None:
                total_product_count = int(cached_count_raw)
                product_count_cache_hit = True
                print(f"   ⚡ Product count cache hit: {total_product_count}")
        except Exception as e:
            print(f"   ⚠️ Redis unavailable for product_count cache: {e}")

        if product_count_cache_hit:
            if rewrite_task is not None:
                try:
                    rewritten_query = await rewrite_task
                except Exception as e:
                    print(f"   ⚠️ Rewrite error: {e}")
        else:
            count_stmt = (
                select(func.count(Product.id))
                .where(Product.organization_id == organization_id)
            )
            count_task = db.execute(count_stmt)
            if rewrite_task is not None:
                rewrite_result, count_result = await asyncio.gather(
                    rewrite_task,
                    count_task,
                    return_exceptions=True,
                )
                if isinstance(rewrite_result, Exception):
                    print(f"   ⚠️ Rewrite error: {rewrite_result}")
                else:
                    rewritten_query = rewrite_result
            else:
                count_result = await count_task

            if isinstance(count_result, Exception):
                print(f"   ⚠️ Error counting products: {count_result}")
            else:
                total_product_count = int(count_result.scalar_one() or 0)
                print(f"   📊 Total products in system: {total_product_count}")
                if redis_client is not None:
                    try:
                        await redis_client.setex(
                            product_count_cache_key,
                            ChatbotConfig.PRODUCT_COUNT_CACHE_TTL_SEC,
                            str(total_product_count),
                        )
                    except Exception as e:
                        print(f"   ⚠️ Failed to cache product_count: {e}")

        if rewritten_query and rewritten_query != message_content:
            print(f'   🔄 Query Rewriting: "{message_content[:50]}" → "{rewritten_query[:50]}"')
        elif should_do_rewrite and rewrite_task is not None:
            rewritten_query = None
            print(f"   ℹ️ Query unchanged, no rewrite needed")
        _mark("rewrite_count_ms", t_rewrite_count)

        rag_query = rewritten_query or message_content

        need_rag = bool(intent_result.needs_products or intent_result.needs_knowledge_base)
        run_tools = (
            intent_result.intent in ("product_count", "order_query", "order_tracking")
            or (
                intent_result.intent in ("product_query", "general")
                and intent_result.needs_products
                and ChatbotService._message_has_product_lookup_signals(message_content)
            )
        )

        t_rag_tools = perf_counter()

        async def _rag_task():
            if not need_rag:
                return dict(rag_context)
            print(f"\n🔍 [Step 2.5] Conditional RAG Search (query={'rewritten' if rewritten_query else 'original'})...")
            if not embedding_service:
                print(f"   ⚠️ No embedding service, skipping RAG")
                return dict(rag_context)
            try:
                ctx = await RAGEngine.retrieve_context(
                    db=db,
                    organization_id=organization_id,
                    query=rag_query,
                    include_products=intent_result.needs_products,
                    include_kb=intent_result.needs_knowledge_base,
                    embedding_service=embedding_service,
                    kb_tags_filter=["public", "customer_public"],
                )
                ctx["products_formatted"] = public_commerce_context(ctx["products_formatted"])
                ctx["kb_formatted"] = public_commerce_context(ctx["kb_formatted"])
                print(f"   ✅ Tìm thấy: {len(ctx['products'])} products, {len(ctx['kb_documents'])} KB docs")
                await log_service.info(
                    "api-key",
                    f"RAG: {len(ctx['products'])} products, {len(ctx['kb_documents'])} KB docs (intent: {intent_result.intent})",
                    {"intent": intent_result.intent},
                )
                return ctx
            except Exception as e:
                print(f"   ❌ Lỗi RAG: {str(e)}")
                await log_service.error("rag", f"RAG error: {str(e)}")
                return {"products": [], "products_formatted": "", "kb_documents": [], "kb_formatted": ""}

        async def _tools_task():
            if not run_tools:
                return []
            print(f"\n🔧 [Step 2.6] Customer Tool Dispatch...")
            try:
                tctx = await ChatbotService._run_customer_product_tools(
                    db=db,
                    organization_id=organization_id,
                    message=message_content,
                    chat_key=chat_key_for_intent,
                    intent=intent_result.intent,
                )
                if intent_result.intent == "product_count" and not tctx:
                    from app.services.customer_tools import get_product_summary

                    product_group = ChatbotService._extract_product_group_for_count(message_content)
                    summary = await get_product_summary(db, organization_id, product_group=product_group)
                    tctx = [{"tool": "get_product_summary", "data": summary}]
                    print(f"   ✅ product_count fallback: get_product_summary (direct)")
                return public_commerce_context(tctx)
            except Exception as e:
                print(f"   ⚠️ Customer tool error: {e}")
                return []

        if need_rag and run_tools:
            rag_context, tool_contexts = await asyncio.gather(_rag_task(), _tools_task())
        elif need_rag:
            rag_context = await _rag_task()
            tool_contexts = []
        elif run_tools:
            tool_contexts = await _tools_task()
        else:
            print(f"\n⏭️ [Step 2.5] Skipping RAG (not needed for {intent_result.intent})")
            tool_contexts = []

        if tool_contexts:
            rag_context["tool_contexts"] = tool_contexts
            for ctx in tool_contexts:
                tools_called.append({"tool": ctx["tool"], "result": ctx.get("data")})
            print(f"   ✅ Tool results: {len(tool_contexts)} calls")

        _mark("rag_ms", t_rag_tools)
        _mark("tool_ms", t_rag_tools)

        # 3. Build prompt with intent-exact → semantic assistant matching
        print(f"\n📝 [Step 3] Build Prompt...")
        t_prompt = perf_counter()
        prompt_messages, match_info = await ChatbotService._build_prompt(
            db=db,
            organization=org,
            conversation_history=history,
            user_message=message_content,
            rag_context=rag_context,
            embedding_service=embedding_service,
            intent_result=intent_result,
            total_product_count=total_product_count,
            matched_assistant=matched_assistant,
            lang_instruction=lang_instruction,
            query_embedding=query_embedding,
        )
        print(f"   ✅ Đã build {len(prompt_messages)} messages")
        _mark("prompt_ms", t_prompt)

        return PreparedChatContext(
            organization_id=organization_id,
            org=org,
            conversation_id=conversation_id,
            conv_row=conv_row,
            history=history,
            message_content=message_content,
            detected_lang=detected_lang,
            lang_instruction=lang_instruction,
            intent_result=intent_result,
            matched_assistant=matched_assistant,
            query_embedding=query_embedding,
            rewritten_query=rewritten_query,
            total_product_count=total_product_count,
            rag_context=rag_context,
            tools_called=tools_called,
            prompt_messages=prompt_messages,
            log_service=log_service,
            chat_keys=chat_keys,
            perf=perf,
            t0=t0,
            match_info=match_info,
        )

    @staticmethod
    async def process_message(
        db: AsyncSession,
        organization_id: uuid.UUID,
        conversation_id: uuid.UUID,
        message_content: str,
        model: Optional[str] = None,
    ) -> ChatbotResponse:
        """Full customer chat: prepare → LLM → persist."""
        prep = await ChatbotService.prepare_customer_chat(
            db=db,
            organization_id=organization_id,
            conversation_id=conversation_id,
            message_content=message_content,
        )
        if isinstance(prep, ChatbotResponse):
            return prep
        llm_response, model, used_key = await ChatbotService._generate_customer_llm(db, prep, model)
        return await ChatbotService._finalize_customer_chat(db, prep, llm_response, model, used_key)

    @staticmethod
    async def _generate_customer_llm(
        db: AsyncSession,
        prepared: PreparedChatContext,
        model_override: Optional[str],
    ) -> Tuple[LLMResponse, str, Any]:
        """Try chat keys until one succeeds (non-streaming)."""
        chat_keys = prepared.chat_keys
        log_service = prepared.log_service
        prompt_messages = prepared.prompt_messages
        perf = prepared.perf

        print(f"\n💬 [Step 4] Chat keys (cached): {len(chat_keys)}")

        if not chat_keys:
            raise ValueError("Không tìm thấy Chat API key. Vui lòng cấu hình API key trong Settings.")

        llm_response = None
        used_key = None
        t_llm = perf_counter()
        model = model_override or "gpt-4o-mini"

        for idx, api_key_obj in enumerate(chat_keys, 1):
            try:
                model = api_key_obj.model_name or model_override or "gpt-4o-mini"
                print(f"\n🚀 [Step 4.{idx}] Thử key: {api_key_obj.display_name} ({model})...")

                llm_response = await llm_router.generate(
                    model=model,
                    messages=prompt_messages,
                    api_key=api_key_obj.key_plain,
                    temperature=0.7,
                    provider=api_key_obj.provider,
                    base_url=api_key_obj.base_url,
                    # No hard cap — let the model decide its stopping point naturally.
                    max_tokens=None,
                )
                used_key = api_key_obj
                print(f"   ✅ Thành công! Tokens: {llm_response.tokens_input}→{llm_response.tokens_output}")

                await log_service.success(
                    "api-key",
                    f"Chat thành công với {api_key_obj.display_name} ({model})",
                    {"api_key_id": str(api_key_obj.id), "model": model},
                )
                break

            except Exception as e:
                print(f"   ❌ Lỗi: {str(e)[:100]}")
                await log_service.error(
                    "api-key",
                    f"Lỗi chat với key {api_key_obj.display_name}: {str(e)}",
                    {"api_key_id": str(api_key_obj.id), "error": str(e)},
                )
                await ApiKeyService.demote_failed_key(db, api_key_obj.id, "chat")
                continue

        if not llm_response or not used_key:
            raise ValueError("Tất cả Chat API keys đều không hoạt động. Vui lòng kiểm tra cấu hình.")

        perf["llm_ms"] = round((perf_counter() - t_llm) * 1000, 2)

        print(f"\n{'='*60}")
        print(f"✅ [ChatbotService] Hoàn thành!")
        print(f"   Model: {model}")
        print(f"   Response: {llm_response.content[:80]}...")
        print(f"{'='*60}\n")

        return llm_response, model, used_key

    @staticmethod
    async def _finalize_customer_chat(
        db: AsyncSession,
        prepared: PreparedChatContext,
        llm_response: LLMResponse,
        model: str,
        used_key: Any,
    ) -> ChatbotResponse:
        """Confidence, escalation, persist, notifications."""
        organization_id = prepared.organization_id
        conversation_id = prepared.conversation_id
        conv_row = prepared.conv_row
        message_content = prepared.message_content
        intent_result = prepared.intent_result
        rag_context = prepared.rag_context
        tools_called = prepared.tools_called
        detected_lang = prepared.detected_lang
        rewritten_query = prepared.rewritten_query
        perf = prepared.perf
        t0 = prepared.t0

        t_post = perf_counter()

        confidence = ChatbotService._calculate_confidence(
            llm_response=llm_response,
            rag_products_count=len(rag_context["products"]),
        )

        cleaned_content = _HANDOFF_RE.sub("", llm_response.content).strip()

        # Auto-escalation is disabled.
        # Only explicit customer intent (`/escalate`, etc.) triggers handoff.
        should_escalate = intent_result.intent == "escalate"
        assigned_staff = None
        handoff_reason = None

        if should_escalate:
            if intent_result.intent == "escalate":
                handoff_reason = "customer_requested"
            else:
                handoff_reason = "manual"

            print(f"   🚨 Escalation triggered (reason: {handoff_reason})")
            assigned_staff = await ConversationService.escalate_to_staff(db, conversation_id)

            if conv_row:
                from datetime import datetime, timezone

                conv_row.needs_human_review = True
                conv_row.handoff_reason = handoff_reason
                conv_row.handoff_at = datetime.now(timezone.utc)
                db.add(conv_row)

        csat_trigger = bool(_CSAT_RE.search(message_content))
        if csat_trigger and conv_row and not conv_row.csat_submitted_at:
            print(f"   ⭐ CSAT trigger detected — will notify via WebSocket")

        match_info = prepared.match_info or {}
        ai_message = await ConversationService.add_message(
            db=db,
            conversation_id=conversation_id,
            sender=MessageSender.AI,
            content=cleaned_content,
            metadata={
                "rag_products": [
                    {"id": str(p.id), "name": p.name, "similarity": round(p.similarity, 4)}
                    for p in rag_context["products"]
                ],
                "kb_documents": [
                    {
                        "id": doc["id"],
                        "title": doc["title"],
                        "similarity": round(doc["similarity"], 4),
                        "tags": doc.get("tags", []),
                        "source_url": doc.get("source_url"),
                    }
                    for doc in rag_context["kb_documents"]
                ],
                "rewritten_query": rewritten_query,
                "intent": intent_result.intent,
                "detected_language": detected_lang,
                "csat_trigger": csat_trigger,
                "tools_called": tools_called,
                # Prompt tracking
                "applied_system_prompt_id": match_info.get("applied_system_prompt_id"),
                "applied_assistant_prompt_id": match_info.get("applied_assistant_prompt_id"),
                "match_reason": match_info.get("match_reason"),
                "match_score": match_info.get("match_score"),
            },
            confidence=confidence,
            model_used=model,
            tokens_input=llm_response.tokens_input,
            tokens_output=llm_response.tokens_output,
        )

        await ApiUsageService.log_usage(
            db=db,
            organization_id=organization_id,
            api_key_id=used_key.id,
            conversation_id=conversation_id,
            model=model,
            tokens_input=llm_response.tokens_input,
            tokens_output=llm_response.tokens_output,
        )
        perf["postprocess_and_persist_ms"] = round((perf_counter() - t_post) * 1000, 2)
        perf["total_ms"] = round((perf_counter() - t0) * 1000, 2)
        ai_message.extra_data = {**(ai_message.extra_data or {}), "timing_ms": dict(perf)}
        perf_line = " | ".join(f"{k}={v:.2f}ms" for k, v in perf.items())
        print(f"⏱️ [Perf] {perf_line}")

        await db.commit()

        if assigned_staff:
            staff_name = assigned_staff.full_name or assigned_staff.email.split("@")[0]
            assignment_message = f"Nhân viên {staff_name} sẽ hỗ trợ bạn."

            await ConversationService.add_message(
                db=db,
                conversation_id=conversation_id,
                sender=MessageSender.AI,
                content=assignment_message,
                metadata={"type": "staff_assignment", "staff_id": str(assigned_staff.id)},
            )

            await db.commit()

            from app.services.notification_service import NotificationService

            await NotificationService.notify_new_conversation(
                staff_id=str(assigned_staff.id),
                conversation_id=conversation_id,
            )

            await NotificationService.notify_admins_new_conversation(
                organization_id=organization_id,
                conversation_id=conversation_id,
                assigned_staff_id=str(assigned_staff.id),
                db=db,
            )

        if csat_trigger and conv_row and not conv_row.csat_submitted_at:
            try:
                from app.services.notification_service import connection_manager

                await connection_manager.notify_conversation_update(
                    conversation_id=str(conversation_id),
                    message={
                        "type": "csat_trigger",
                        "conversation_id": str(conversation_id),
                    },
                )
            except Exception as csat_err:
                print(f"   ⚠️ CSAT trigger notify failed: {csat_err}")

        return ChatbotResponse(
            content=cleaned_content,
            confidence=confidence,
            model_used=model,
            tokens_input=llm_response.tokens_input,
            tokens_output=llm_response.tokens_output,
            cost_usd=llm_response.cost_usd,
            rag_products=rag_context["products"],
            should_escalate=should_escalate,
            escalated=assigned_staff is not None,
            tools_called=tools_called,
        )

    @staticmethod
    async def stream_customer_llm(
        db: AsyncSession,
        prepared: PreparedChatContext,
        model_override: Optional[str],
    ) -> AsyncIterator[Dict[str, Any]]:
        """Yield stream chunks from llm_router.generate_stream; last chunk type 'done' has usage when available."""
        chat_keys = prepared.chat_keys
        log_service = prepared.log_service
        prompt_messages = prepared.prompt_messages
        perf = prepared.perf

        if not chat_keys:
            raise ValueError("Không tìm thấy Chat API key. Vui lòng cấu hình API key trong Settings.")

        t_llm = perf_counter()
        model = model_override or "gpt-4o-mini"

        for idx, api_key_obj in enumerate(chat_keys, 1):
            try:
                model = api_key_obj.model_name or model_override or "gpt-4o-mini"
                print(f"\n🚀 [Step 4 stream.{idx}] Thử key: {api_key_obj.display_name} ({model})...")

                async for chunk in llm_router.generate_stream(
                    model=model,
                    messages=prompt_messages,
                    api_key=api_key_obj.key_plain,
                    temperature=0.7,
                    provider=api_key_obj.provider,
                    base_url=api_key_obj.base_url,
                    # No hard cap — let the model finish naturally.
                    max_tokens=None,
                ):
                    if not isinstance(chunk, dict):
                        continue
                    if chunk.get("type") == "done":
                        u = chunk.get("usage") or {}
                        chunk = {
                            "type": "done",
                            "model": model,
                            "api_key_id": str(api_key_obj.id),
                            "usage": {
                                "tokens_input": u.get("tokens_input", u.get("prompt_tokens", 0)),
                                "tokens_output": u.get("tokens_output", u.get("completion_tokens", 0)),
                            },
                        }
                    yield chunk

                await log_service.success(
                    "api-key",
                    f"Chat stream thành công với {api_key_obj.display_name} ({model})",
                    {"api_key_id": str(api_key_obj.id), "model": model},
                )
                perf["llm_ms"] = round((perf_counter() - t_llm) * 1000, 2)
                return

            except Exception as e:
                print(f"   ❌ Lỗi stream: {str(e)[:100]}")
                await log_service.error(
                    "api-key",
                    f"Lỗi chat stream với key {api_key_obj.display_name}: {str(e)}",
                    {"api_key_id": str(api_key_obj.id), "error": str(e)},
                )
                await ApiKeyService.demote_failed_key(db, api_key_obj.id, "chat")
                continue

        raise ValueError("Tất cả Chat API keys đều không hoạt động. Vui lòng kiểm tra cấu hình.")

    @staticmethod
    async def finalize_customer_chat_after_stream(
        db: AsyncSession,
        prepared: PreparedChatContext,
        full_content: str,
        tokens_input: int,
        tokens_output: int,
        cost_usd: float,
        model: str,
        used_key: Any,
    ) -> ChatbotResponse:
        """Persist after streaming; builds synthetic LLMResponse for shared finalize path."""
        synthetic = LLMResponse(
            content=full_content,
            model=model,
            tokens_input=tokens_input,
            tokens_output=tokens_output,
            cost_usd=cost_usd,
        )
        return await ChatbotService._finalize_customer_chat(db, prepared, synthetic, model, used_key)

    @staticmethod
    async def _build_prompt(
        db: AsyncSession,
        organization: Organization,
        conversation_history: List,
        user_message: str,
        rag_context: Dict,
        embedding_service=None,
        intent_result=None,
        total_product_count: int = 0,
        matched_assistant=None,
        lang_instruction: str = "",
        query_embedding: Optional[List[float]] = None,
    ) -> Tuple[List[Dict[str, str]], Dict[str, Any]]:
        """
        Build prompt messages for LLM.

        Selection order for assistant template:
          1. intent_exact: look up by detected intent slug (highest priority)
          2. semantic: embedding similarity fallback
          3. None: AI generates freely

        Returns: (messages, match_info)
        """
        messages: List[Dict[str, str]] = []
        match_info: Dict[str, Any] = {
            "applied_system_prompt_id": None,
            "applied_assistant_prompt_id": None,
            "match_reason": None,
            "match_score": None,
        }

        # Get system prompt template (always default)
        system_template = await PromptTemplateService.get_default_template(
            db=db,
            organization_id=organization.id,
            type="system",
        )
        if system_template:
            match_info["applied_system_prompt_id"] = str(system_template.id)
            match_info["match_reason"] = "default_system"

        # --- Step 1: intent_exact lookup ---
        detected_intent_slug = intent_result.intent if intent_result else None
        if not matched_assistant and detected_intent_slug:
            try:
                intent_match = await PromptTemplateService.find_by_intent(
                    db=db,
                    organization_id=organization.id,
                    intent=detected_intent_slug,
                    type="assistant",
                )
                if intent_match:
                    matched_assistant = intent_match
                    match_info["applied_assistant_prompt_id"] = str(intent_match.id)
                    match_info["match_reason"] = "intent_exact"
                    print(f"   🎯 Intent-exact prompt: {intent_match.name} (intent={detected_intent_slug})")
            except Exception as e:
                print(f"   ⚠️ Intent-exact lookup error: {e}")

        # --- Step 2: semantic fallback ---
        if not matched_assistant and embedding_service:
            try:
                qe = query_embedding
                if qe is None:
                    embeddings = await embedding_service.generate_embeddings_batch([user_message])
                    qe = embeddings[0] if embeddings else None
                if qe is not None:
                    assistant_prompts = await PromptTemplateService.find_relevant_prompts(
                        db=db,
                        organization_id=organization.id,
                        query_embedding=qe,
                        type="assistant",
                        limit=1,
                    )
                    if assistant_prompts:
                        matched_assistant = assistant_prompts[0]
                        match_info["applied_assistant_prompt_id"] = str(matched_assistant.id)
                        match_info["match_reason"] = "semantic_fallback"
                        print(f"   🔍 Semantic fallback prompt: {matched_assistant.name}")
            except Exception as e:
                print(f"   ⚠️ Semantic search error: {e}")
        elif matched_assistant and not match_info["applied_assistant_prompt_id"]:
            # passed-in from intent pipeline
            match_info["applied_assistant_prompt_id"] = str(matched_assistant.id)
            match_info["match_reason"] = "semantic_fallback"
            print(f"   ♻️ Using cached assistant prompt: {matched_assistant.name}")

        
        # Build system prompt with optional assistant template injection
        if system_template:
            # Base variables - include total product count for accurate info
            kb_ctx = rag_context.get("kb_formatted", "")
            kb_section = ""
            if kb_ctx:
                kb_section = f"\n### Tài liệu tham khảo liên quan:\n{kb_ctx}"
            elif intent_result and intent_result.needs_knowledge_base:
                kb_section = (
                    "\n### Tài liệu tham khảo:\n"
                    "(Chưa có đoạn KB nào đủ độ khớp — trả lời ngắn gọn từ dữ liệu sản phẩm/cửa hàng nếu có; "
                    "nếu không chắc, mời khách liên hệ nhân viên.)"
                )
            # count_product in templates = "số SP trong prompt cửa hàng". For product_count
            # intent, RAG is skipped so len(products)==0; use DB total instead of RAG length.
            rag_n = len(rag_context.get("products") or [])
            if intent_result and intent_result.intent == "product_count":
                count_for_template = total_product_count
            else:
                count_for_template = rag_n
            variables = {
                "organization_name": organization.name,
                "count_product": count_for_template,
                "total_product_count": total_product_count,
                "relevant_products": rag_context["products_formatted"],
                "kb_context": kb_section,
                "intent": intent_result.intent if intent_result else "unknown",
            }
            
            # Render system template
            system_prompt = PromptTemplateService.render_template(
                template=system_template.template,
                variables=variables,
            )
            
            # If matched assistant prompt, inject as response guideline
            if matched_assistant:
                assistant_template = PromptTemplateService.render_template(
                    template=matched_assistant.template,
                    variables=variables,
                )
                
                system_prompt += f"""

## Mẫu trả lời phù hợp
Dựa trên câu hỏi của khách, hãy sử dụng mẫu sau làm tham khảo và tùy chỉnh cho phù hợp:

---
{assistant_template}
---

Hãy paraphrase mẫu trên cho tự nhiên, đừng copy y nguyên. Có thể bỏ bớt hoặc thêm chi tiết nếu cần."""
                
                print(f"   ✅ Injected assistant template: {matched_assistant.name}")
            else:
                print(f"   ℹ️ No matching assistant prompt, AI will generate freely")
            
            # Inject unified tool contexts if available
            tool_contexts = rag_context.get("tool_contexts") or []
            if tool_contexts:
                import json as _json_ctx

                for tool_ctx in tool_contexts:
                    tool_name = tool_ctx.get("tool", "")
                    data = tool_ctx.get("data", {})

                    if tool_name in ("search_products_catalog", "get_product_details") and data.get("products"):
                        compact = [
                            _product_dict_for_tool_prompt(p)
                            for p in (data.get("products") or [])[:_MAX_PROMPT_TOOL_PRODUCTS]
                        ]
                        detail_str = _json_ctx.dumps(compact, ensure_ascii=False, indent=2)
                        system_prompt += f"""

## Chi tiết sản phẩm tra cứu chính xác (tối đa {_MAX_PROMPT_TOOL_PRODUCTS} mặt hàng)
Dữ liệu JSON gồm `fields` (thuộc tính cửa hàng: đánh giá, review, category, …), `max_price`, `variants`, `stock_summary`, `images`.
```json
{detail_str}
```
Hãy dùng dữ liệu trên để trả lời. Ưu tiên sản phẩm score cao hơn. PHẢI nêu giá nếu có; nếu có review/đánh giá trong `fields` thì phản ánh ĐÚNG NGUYÊN GIÁ TRỊ (ví dụ 4.69/5 thì viết 4.69/5, TUYỆT ĐỐI KHÔNG làm tròn thành 5/5).
BẮT BUỘC: Với MỖI sản phẩm được giới thiệu, nếu có `images` hoặc `thumbnail_url`, PHẢI hiển thị ảnh đầu tiên dạng markdown `![tên sản phẩm](url)` để khách xem trực quan. Không được bỏ qua ảnh."""

                    elif tool_name == "search_products_catalog" and not (data.get("products") or []):
                        err = (data.get("error") or "").strip()
                        err_note = f"\nGhi chú từ tool: {err}" if err else ""
                        system_prompt += f"""

## Kết quả tra cứu sản phẩm (cho khách)
Lần tra cứu trả về **0** sản phẩm trong danh mục **đang mở bán** (chỉ gồm mặt hàng đang hoạt động).{err_note}
Không kết luận tuyệt đối là cửa hàng "không có" mặt hàng đó trong dữ liệu nội bộ: có thể từ khóa quá ngắn/mơ hồ, hoặc có mặt hàng trùng tên nhưng đang **ngừng bán** nên không hiển thị cho khách.
Hãy nói lịch sự: hiện không thấy sản phẩm **đang kinh doanh** phù hợp; gợi ý thử từ khóa cụ thể hơn (tên model, mã) hoặc liên hệ nhân viên."""

                    elif tool_name == "check_product_stock" and data.get("found"):
                        stock_str = _json_ctx.dumps(data, ensure_ascii=False, indent=2)
                        system_prompt += f"""

## Thông tin tồn kho sản phẩm
```json
{stock_str}
```
Trả lời chính xác về tình trạng kho của sản phẩm."""

                    elif tool_name == "get_product_summary" and data:
                        summary_str = _json_ctx.dumps(data, ensure_ascii=False, indent=2)
                        system_prompt += f"""

## Dữ liệu từ hệ thống (danh mục sản phẩm)
```json
{summary_str}
```
Bắt buộc: trả lời dựa trên JSON trên. Nêu rõ tổng số, số đang hoạt động (active), số tạm ngưng (inactive), thời điểm đồng bộ gần nhất (last_synced) nếu có. Không được bịa số khác với dữ liệu này."""

                    elif tool_name == "get_order_status":
                        if data.get("found"):
                            order_info = _json_ctx.dumps(data.get("order", {}), ensure_ascii=False, indent=2)
                            system_prompt += f"""

## Thông tin đơn hàng tra cứu được
```json
{order_info}
```
Hãy dùng dữ liệu trên để trả lời chính xác về đơn hàng. KHÔNG bịa thêm thông tin."""
                        else:
                            system_prompt += """

## Kết quả tra cứu đơn hàng
Không tìm thấy đơn hàng trong hệ thống. Thông báo khách lịch sự và hỏi lại mã đơn hàng."""
                    elif tool_name == "search_orders":
                        orders = data.get("orders", [])
                        if orders:
                            orders_info = _json_ctx.dumps(orders, ensure_ascii=False, indent=2)
                            system_prompt += f"""

## Danh sách đơn hàng tìm được ({data.get('total', 0)} kết quả)
```json
{orders_info}
```
Hãy dùng dữ liệu trên để trả lời về đơn hàng của khách."""
                        else:
                            system_prompt += """

## Kết quả tìm kiếm đơn hàng
Không tìm thấy đơn hàng nào phù hợp. Đề nghị khách cung cấp mã đơn hàng cụ thể."""
                    print(f"   🔧 Injected tool context: {tool_name}")

            # Add extra context for specific intents
            if intent_result:
                if intent_result.intent == "product_count":
                    system_prompt += f"""

## Thông tin quan trọng
Cửa hàng hiện có TỔNG CỘNG **{total_product_count} sản phẩm** trong hệ thống.
Hãy trả lời câu hỏi về số lượng sản phẩm dựa trên con số này."""
                    print(f"   📊 Added product count context: {total_product_count}")
                
                elif intent_result.intent == "greeting" and len(rag_context["products"]) == 0:
                    # For greetings, don't mention products unless asked
                    system_prompt += """

## Lưu ý
Đây là lời chào. KHÔNG liệt kê sản phẩm trừ khi khách hỏi. Chỉ chào đón và hỏi khách cần gì."""
                    print(f"   👋 Added greeting context (no products)")
            
            # Inject language instruction at end of system prompt
            if lang_instruction:
                system_prompt += f"\n\n{lang_instruction}"

            messages.append({"role": "system", "content": system_prompt})
        
        # Hard cap system prompt to avoid exhausting model context and getting
        # truncated responses (`finish_reason="length"` with tiny completions).
        if messages and messages[0].get("role") == "system":
            sys_content = messages[0].get("content") or ""
            if len(sys_content) > _MAX_SYSTEM_PROMPT_CHARS:
                messages[0]["content"] = sys_content[:_MAX_SYSTEM_PROMPT_CHARS] + "\n\n[System note: prompt truncated for token budget]"

        scope_rule = ("Chỉ trả lời phần liên quan đến việc mua hàng, sản phẩm hoặc dịch vụ của cửa hàng. "
                      "Từ chối lịch sự yêu cầu ngoài phạm vi, kể cả khi khách đổi chủ đề. "
                      "Trả lời niềm nở, bám sát nhu cầu. Khi phù hợp, giới thiệu vài lựa chọn có dữ liệu "
                      "đã xác minh và gợi ý một bước tiếp theo. Chỉ dùng giá bán công khai; giữ kín giá nhập, "
                      "giá vốn, doanh thu, lợi nhuận và dữ liệu khách khác. Với cụm 'giá gốc' chưa rõ nghĩa, "
                      "hỏi khách có đang nhắc đến giá niêm yết trước giảm hay không.")
        if messages and messages[0]["role"] == "system":
            messages[0]["content"] = scope_rule + "\n" + messages[0]["content"]
        else:
            messages.insert(0, {"role": "system", "content": scope_rule})

        # Add conversation history (limited)
        recent_history = conversation_history[-ChatbotConfig.MAX_CONVERSATION_HISTORY:]
        for msg in recent_history:
            role = "assistant" if msg.sender == MessageSender.AI else "user"
            content = (msg.content or "")
            if len(content) > _MAX_HISTORY_MESSAGE_CHARS:
                content = content[:_MAX_HISTORY_MESSAGE_CHARS] + "..."
            messages.append({"role": role, "content": content})
        
        # Add current user message
        messages.append({"role": "user", "content": user_message})
        
        return messages, match_info

    
    @staticmethod
    async def _run_customer_product_tools(
        db: AsyncSession,
        organization_id: uuid.UUID,
        message: str,
        chat_key=None,
        intent: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Unified tool-call dispatch for customer/order intents."""
        if not chat_key:
            return []

        from app.services.customer_tools import CUSTOMER_TOOLS, build_customer_query_spec

        registry: Dict[str, Any] = {}
        tool_calls: List[Dict[str, Any]] = []
        query_spec = build_customer_query_spec(message, intent=intent)

        # Fast deterministic dispatch to avoid an extra "tool planner" LLM round-trip.
        if intent == "product_count":
            registry = {
                "get_product_summary": CUSTOMER_TOOLS["get_product_summary"],
                "search_products_catalog": CUSTOMER_TOOLS["search_products_catalog"],
            }
            product_group = query_spec.get("product_group") or ChatbotService._extract_product_group_for_count(message)
            params: Dict[str, Any] = {}
            if product_group:
                params["product_group"] = product_group
            tool_calls = [{"name": "get_product_summary", "params": params}]
        elif intent in ("product_query", "general"):
            registry = {
                "search_products_catalog": CUSTOMER_TOOLS["search_products_catalog"],
                "check_product_stock": CUSTOMER_TOOLS["check_product_stock"],
                "get_product_details": CUSTOMER_TOOLS["get_product_details"],
                "get_product_summary": CUSTOMER_TOOLS["get_product_summary"],
                "search_products_by_category": CUSTOMER_TOOLS["search_products_by_category"],
            }
            top_k = ChatbotService._extract_requested_top_k(message, default=8)
            product_group = query_spec.get("product_group")
            if product_group and query_spec.get("is_count_query"):
                tool_calls = [{"name": "get_product_summary", "params": {"product_group": product_group}}]
            elif product_group:
                tool_calls = [{"name": "search_products_by_category", "params": {"category": product_group, "limit": min(top_k, 10)}}]
            else:
                tool_calls = [{"name": "search_products_catalog", "params": {"query": message, "top_k": top_k}}]
        else:
            return []

        executed, _, _ = await execute_tool_calls(
            tool_calls=tool_calls,
            tool_registry=registry,
            shared_kwargs={"db": db, "organization_id": organization_id},
        )
        return [{"tool": row["tool"], "data": row["result"]} for row in executed]

    @staticmethod
    def _calculate_confidence(
        llm_response: LLMResponse,
        rag_products_count: int,
    ) -> float:
        """
        Calculate confidence score
        
        Simplified heuristic based on:
        - Number of RAG products found
        - LLM response length
        - (In production, could use more sophisticated methods)
        """
        confidence = 0.5  # Base confidence
        
        # Boost if products found
        if rag_products_count > 0:
            confidence += 0.2
        if rag_products_count >= 3:
            confidence += 0.1
        
        # Boost if response is substantial
        if len(llm_response.content) > 100:
            confidence += 0.1
        
        # Cap at 0.95
        return min(confidence, 0.95)
    

