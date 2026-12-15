"""
Tests for prompt selection priority: intent_exact > semantic_fallback > None.
Also verifies that match_info is populated correctly.
"""
import sys
import os
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


# ---------------------------------------------------------------------------
# Helpers / fake objects
# ---------------------------------------------------------------------------

def _fake_prompt(name="test", type="assistant", trigger_mode="semantic",
                 trigger_intent=None, priority=100, is_active=True):
    p = MagicMock()
    p.id = uuid.uuid4()
    p.name = name
    p.type = type
    p.trigger_mode = trigger_mode
    p.trigger_intent = trigger_intent
    p.priority = priority
    p.is_active = is_active
    p.template = f"Template for {name}: {{organization_name}}"
    p.variables = ["organization_name"]
    p.is_default = False
    p.needs_products = True
    p.needs_knowledge_base = False
    return p


# ---------------------------------------------------------------------------
# Tests for PromptTemplateService.find_by_intent
# ---------------------------------------------------------------------------

class TestFindByIntent:
    """Unit tests for the intent-exact lookup."""

    @pytest.mark.asyncio
    async def test_returns_none_when_no_match(self):
        from app.services.prompt_service import PromptTemplateService

        db = AsyncMock()
        execute_result = MagicMock()
        execute_result.scalar_one_or_none.return_value = None
        db.execute = AsyncMock(return_value=execute_result)

        result = await PromptTemplateService.find_by_intent(
            db=db,
            organization_id=uuid.uuid4(),
            intent="greeting",
            type="assistant",
        )
        assert result is None

    @pytest.mark.asyncio
    async def test_returns_matching_prompt(self):
        from app.services.prompt_service import PromptTemplateService

        db = AsyncMock()
        prompt = _fake_prompt(name="Greeting", trigger_mode="intent_exact", trigger_intent="greeting")
        execute_result = MagicMock()
        execute_result.scalar_one_or_none.return_value = prompt
        db.execute = AsyncMock(return_value=execute_result)

        result = await PromptTemplateService.find_by_intent(
            db=db,
            organization_id=uuid.uuid4(),
            intent="greeting",
            type="assistant",
        )
        assert result is prompt
        assert result.name == "Greeting"


# ---------------------------------------------------------------------------
# Tests for create_template with new fields
# ---------------------------------------------------------------------------

class TestCreateTemplateWithRuleFields:
    """Verify new trigger_mode/trigger_intent/priority fields are persisted."""

    @pytest.mark.asyncio
    async def test_create_with_intent_exact(self):
        from app.services.prompt_service import PromptTemplateService

        db = AsyncMock()
        db.add = MagicMock()
        db.flush = AsyncMock()

        # Patch existing-default check to return empty
        execute_result = MagicMock()
        execute_result.scalars.return_value.all.return_value = []
        db.execute = AsyncMock(return_value=execute_result)

        org_id = uuid.uuid4()
        template = await PromptTemplateService.create_template(
            db=db,
            organization_id=org_id,
            name="Intent Greeting",
            template="Hello {organization_name}!",
            type="assistant",
            trigger_mode="intent_exact",
            trigger_intent="greeting",
            priority=10,
        )

        assert template.trigger_mode == "intent_exact"
        assert template.trigger_intent == "greeting"
        assert template.priority == 10

    @pytest.mark.asyncio
    async def test_create_defaults_to_semantic(self):
        from app.services.prompt_service import PromptTemplateService

        db = AsyncMock()
        db.add = MagicMock()
        db.flush = AsyncMock()

        execute_result = MagicMock()
        execute_result.scalars.return_value.all.return_value = []
        db.execute = AsyncMock(return_value=execute_result)

        org_id = uuid.uuid4()
        template = await PromptTemplateService.create_template(
            db=db,
            organization_id=org_id,
            name="Generic",
            template="Generic template",
            type="assistant",
        )

        assert template.trigger_mode == "semantic"
        assert template.trigger_intent is None
        assert template.priority == 100


# ---------------------------------------------------------------------------
# Tests for _build_prompt selection order
# ---------------------------------------------------------------------------

class TestBuildPromptSelectionOrder:
    """
    Verifies the selection order:
    1. intent_exact match (if detected_intent given)
    2. semantic fallback
    3. None (no assistant)
    """

    def _fake_org(self, org_id=None):
        org = MagicMock()
        org.id = org_id or uuid.uuid4()
        org.name = "Test Shop"
        org.parent_id = None
        org.settings = {}
        return org

    def _default_system_prompt(self):
        p = _fake_prompt(name="Default System", type="system")
        p.is_default = True
        p.template = "You are assistant for {organization_name}. Products: {relevant_products}"
        return p

    @pytest.mark.asyncio
    async def test_intent_exact_wins_over_semantic(self):
        """When intent_exact match exists, it should be preferred over semantic."""
        from app.services.chatbot_service import ChatbotService
        from app.services.prompt_service import PromptTemplateService

        org = self._fake_org()
        system_prompt = self._default_system_prompt()
        system_prompt.id = uuid.uuid4()

        intent_assistant = _fake_prompt(
            name="Intent-Greeting", type="assistant",
            trigger_mode="intent_exact", trigger_intent="greeting"
        )
        semantic_assistant = _fake_prompt(
            name="Semantic-Fallback", type="assistant",
            trigger_mode="semantic"
        )

        with (
            patch.object(
                PromptTemplateService, "get_default_template",
                AsyncMock(return_value=system_prompt)
            ),
            patch.object(
                PromptTemplateService, "find_by_intent",
                AsyncMock(return_value=intent_assistant)
            ),
            patch.object(
                PromptTemplateService, "find_relevant_prompts",
                AsyncMock(return_value=[semantic_assistant])
            ),
        ):
            db = AsyncMock()
            rag_context = {
                "products": [], "products_formatted": "",
                "kb_documents": [], "kb_formatted": "",
            }
            messages, match_info = await ChatbotService._build_prompt(
                db=db,
                organization=org,
                conversation_history=[],
                user_message="xin chào",
                rag_context=rag_context,
                embedding_service=None,
                intent_result=MagicMock(intent="greeting", needs_products=False, needs_knowledge_base=False),
                total_product_count=0,
                matched_assistant=None,
                lang_instruction="",
                query_embedding=None,
            )

        assert match_info["match_reason"] == "intent_exact"
        assert match_info["applied_assistant_prompt_id"] == str(intent_assistant.id)
        assert match_info["applied_system_prompt_id"] == str(system_prompt.id)

    @pytest.mark.asyncio
    async def test_semantic_fallback_when_no_intent_match(self):
        """When no intent_exact match, should fall back to semantic."""
        from app.services.chatbot_service import ChatbotService
        from app.services.prompt_service import PromptTemplateService

        org = self._fake_org()
        system_prompt = self._default_system_prompt()
        system_prompt.id = uuid.uuid4()

        semantic_assistant = _fake_prompt(
            name="Semantic-Fallback", type="assistant",
            trigger_mode="semantic"
        )

        embedding_service = AsyncMock()
        embedding_service.generate_embeddings_batch = AsyncMock(return_value=[[0.1] * 10])

        with (
            patch.object(
                PromptTemplateService, "get_default_template",
                AsyncMock(return_value=system_prompt)
            ),
            patch.object(
                PromptTemplateService, "find_by_intent",
                AsyncMock(return_value=None)  # no intent match
            ),
            patch.object(
                PromptTemplateService, "find_relevant_prompts",
                AsyncMock(return_value=[semantic_assistant])
            ),
        ):
            db = AsyncMock()
            rag_context = {
                "products": [], "products_formatted": "",
                "kb_documents": [], "kb_formatted": "",
            }
            messages, match_info = await ChatbotService._build_prompt(
                db=db,
                organization=org,
                conversation_history=[],
                user_message="sản phẩm nào rẻ nhất?",
                rag_context=rag_context,
                embedding_service=embedding_service,
                intent_result=MagicMock(intent="product_query", needs_products=True, needs_knowledge_base=False),
                total_product_count=10,
                matched_assistant=None,
                lang_instruction="",
                query_embedding=None,
            )

        assert match_info["match_reason"] == "semantic_fallback"
        assert match_info["applied_assistant_prompt_id"] == str(semantic_assistant.id)

    @pytest.mark.asyncio
    async def test_no_assistant_when_none_match(self):
        """When no match found, assistant fields should be None."""
        from app.services.chatbot_service import ChatbotService
        from app.services.prompt_service import PromptTemplateService

        org = self._fake_org()
        system_prompt = self._default_system_prompt()
        system_prompt.id = uuid.uuid4()

        with (
            patch.object(
                PromptTemplateService, "get_default_template",
                AsyncMock(return_value=system_prompt)
            ),
            patch.object(
                PromptTemplateService, "find_by_intent",
                AsyncMock(return_value=None)
            ),
            patch.object(
                PromptTemplateService, "find_relevant_prompts",
                AsyncMock(return_value=[])
            ),
        ):
            db = AsyncMock()
            rag_context = {
                "products": [], "products_formatted": "",
                "kb_documents": [], "kb_formatted": "",
            }
            messages, match_info = await ChatbotService._build_prompt(
                db=db,
                organization=org,
                conversation_history=[],
                user_message="câu hỏi không rõ ràng",
                rag_context=rag_context,
                embedding_service=MagicMock(
                    generate_embeddings_batch=AsyncMock(return_value=[[0.1] * 10])
                ),
                intent_result=MagicMock(intent="general", needs_products=True, needs_knowledge_base=False),
                total_product_count=5,
                matched_assistant=None,
                lang_instruction="",
                query_embedding=None,
            )

        assert match_info["applied_assistant_prompt_id"] is None
        assert match_info["applied_system_prompt_id"] == str(system_prompt.id)
