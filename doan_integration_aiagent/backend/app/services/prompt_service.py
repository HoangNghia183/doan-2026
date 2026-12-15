"""Prompt Template Service - Manage and render prompt templates"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text, and_
from sqlalchemy import text as sa_text
from typing import Dict, Optional, List
import uuid
import re

from app.models import PromptTemplate
from app.constants.intents import is_valid_intent, normalize_intent


class PromptTemplateService:
    """Manage prompt templates with semantic search capability"""
    
    @staticmethod
    async def get_default_template(
        db: AsyncSession,
        organization_id: uuid.UUID,
        type: str = "system",
    ) -> Optional[PromptTemplate]:
        """Get default prompt template"""
        result = await db.execute(
            select(PromptTemplate).where(
                PromptTemplate.organization_id == organization_id,
                PromptTemplate.type == type,
                PromptTemplate.is_default == True,
                PromptTemplate.is_active == True,
            )
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def list_templates(
        db: AsyncSession,
        organization_id: uuid.UUID,
        type: Optional[str] = None,
        category: Optional[str] = None,
    ) -> List[PromptTemplate]:
        """List prompt templates"""
        query = select(PromptTemplate).where(
            PromptTemplate.organization_id == organization_id,
            PromptTemplate.is_active == True,
        )
        
        if type:
            query = query.where(PromptTemplate.type == type)
        if category:
            query = query.where(PromptTemplate.category == category)
        
        result = await db.execute(query)
        return list(result.scalars().all())
    
    @staticmethod
    async def find_relevant_prompts(
        db: AsyncSession,
        organization_id: uuid.UUID,
        query_embedding: List[float],
        type: Optional[str] = None,
        limit: int = 3,
    ) -> List[PromptTemplate]:
        """
        Find prompts most relevant to the query using embedding similarity.
        
        Args:
            db: Database session
            organization_id: Organization UUID
            query_embedding: Embedding vector of the user query
            type: Optional filter by prompt type
            limit: Max number of prompts to return
            
        Returns:
            List of most relevant prompts sorted by similarity
        """
        try:
            from sqlalchemy import literal_column
            from sqlalchemy.orm import Session
            
            # Convert embedding to proper format for pgvector
            embedding_str = "[" + ",".join(str(x) for x in query_embedding) + "]"
            
            # Use raw connection to execute pgvector query
            # This bypasses SQLAlchemy's parameter handling which conflicts with :: cast
            raw_sql = f"""
                SELECT id, (embedding <=> '{embedding_str}'::vector) as distance
                FROM prompt_templates
                WHERE organization_id = '{str(organization_id)}'::uuid
                AND is_active = true
                AND embedding IS NOT NULL
                {"AND type = '" + type + "'" if type else ""}
                ORDER BY distance
                LIMIT {limit}
            """
            
            result = await db.execute(text(raw_sql))
            rows = result.fetchall()
            
            # Convert to PromptTemplate objects
            prompts = []
            for row in rows:
                prompt = await db.get(PromptTemplate, row.id)
                if prompt:
                    prompts.append(prompt)
            
            return prompts
        except Exception as e:
            print(f"find_relevant_prompts error: {e}")
            return []
    
    @staticmethod
    async def generate_prompt_embedding(
        template_text: str,
        embedding_service,
    ) -> Optional[List[float]]:
        """
        Generate embedding for a prompt template.
        
        Args:
            template_text: The prompt template text
            embedding_service: EmbeddingService instance
            
        Returns:
            Embedding vector or None if failed
        """
        try:
            # Use just the first part for embedding (template may be long)
            text_to_embed = template_text[:2000]  # Limit length
            embeddings = await embedding_service.generate_embeddings_batch([text_to_embed])
            return embeddings[0] if embeddings else None
        except Exception as e:
            print(f"Error generating prompt embedding: {e}")
            return None
    
    @staticmethod
    def render_template(
        template: str,
        variables: Dict[str, any]
    ) -> str:
        """
        Render template with variables
        
        Supports {variable_name} syntax
        
        Args:
            template: Template string with {variables}
            variables: Dict of variable values
        
        Returns:
            Rendered string
        """
        rendered = template
        
        for var_name, var_value in variables.items():
            placeholder = "{" + var_name + "}"
            
            # Convert value to string
            if isinstance(var_value, (list, dict)):
                import json
                value_str = json.dumps(var_value, ensure_ascii=False)
            else:
                value_str = str(var_value)
            
            rendered = rendered.replace(placeholder, value_str)
        
        return rendered
    
    @staticmethod
    def extract_variables(template: str) -> List[str]:
        """
        Extract variable names from template
        
        Returns:
            List of variable names
        """
        pattern = r'\{([a-zA-Z_][a-zA-Z0-9_]*)\}'
        matches = re.findall(pattern, template)
        return list(set(matches))  # Remove duplicates
    
    @staticmethod
    async def find_by_intent(
        db: AsyncSession,
        organization_id: uuid.UUID,
        intent: str,
        type: Optional[str] = None,
    ) -> Optional[PromptTemplate]:
        """
        Return the highest-priority active prompt that matches `intent` exactly.

        Used in selection order: intent_exact -> semantic fallback.
        """
        query = (
            select(PromptTemplate)
            .where(
                PromptTemplate.organization_id == organization_id,
                PromptTemplate.trigger_mode == "intent_exact",
                PromptTemplate.trigger_intent == intent,
                PromptTemplate.is_active == True,
            )
            .order_by(PromptTemplate.priority)
            .limit(1)
        )
        if type:
            query = query.where(PromptTemplate.type == type)

        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def create_template(
        db: AsyncSession,
        organization_id: uuid.UUID,
        name: str,
        template: str,
        type: str = "system",
        category: str = "general",
        is_default: bool = False,
        needs_products: bool = True,
        needs_knowledge_base: bool = False,
        trigger_mode: str = "semantic",
        trigger_intent: Optional[str] = None,
        priority: int = 100,
        embedding: List[float] = None,
    ) -> PromptTemplate:
        """Create new prompt template"""
        # Extract variables
        variables = PromptTemplateService.extract_variables(template)
        
        # Unset other defaults if setting this as default
        if is_default:
            result = await db.execute(
                select(PromptTemplate).where(
                    PromptTemplate.organization_id == organization_id,
                    PromptTemplate.type == type,
                    PromptTemplate.is_default == True,
                )
            )
            existing_defaults = result.scalars().all()
            for existing in existing_defaults:
                existing.is_default = False
        
        # Create template
        prompt_template = PromptTemplate(
            organization_id=organization_id,
            name=name,
            type=type,
            category=category,
            template=template,
            variables=variables,
            needs_products=needs_products,
            needs_knowledge_base=needs_knowledge_base,
            trigger_mode=trigger_mode,
            trigger_intent=trigger_intent,
            priority=priority,
            embedding=embedding,
            is_default=is_default,
            is_active=True,
        )
        
        db.add(prompt_template)
        await db.flush()
        return prompt_template
    
    @staticmethod
    async def find_active_by_type_intent(
        db: AsyncSession,
        organization_id: uuid.UUID,
        type: str,
        trigger_intent: str,
    ) -> Optional[PromptTemplate]:
        """Find the currently active intent_exact prompt for (org, type, intent)."""
        result = await db.execute(
            select(PromptTemplate).where(
                and_(
                    PromptTemplate.organization_id == organization_id,
                    PromptTemplate.type == type,
                    PromptTemplate.trigger_mode == "intent_exact",
                    PromptTemplate.trigger_intent == trigger_intent,
                    PromptTemplate.is_active == True,
                )
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def replace_active_prompt(
        db: AsyncSession,
        organization_id: uuid.UUID,
        type: str,
        trigger_intent: str,
        new_prompt_id: uuid.UUID,
    ) -> None:
        """Deactivate any existing active intent_exact prompt for (org, type, intent)
        that is NOT the new prompt (called after saving new/updated prompt)."""
        await db.execute(
            sa_text(
                "UPDATE prompt_templates SET is_active = false "
                "WHERE organization_id = :org_id "
                "  AND type = :type "
                "  AND trigger_mode = 'intent_exact' "
                "  AND trigger_intent = :intent "
                "  AND is_active = true "
                "  AND id != :new_id"
            ),
            {
                "org_id": str(organization_id),
                "type": type,
                "intent": trigger_intent,
                "new_id": str(new_prompt_id),
            },
        )

    @staticmethod
    async def get_prompts_for_context(
        db: AsyncSession,
        organization_id: uuid.UUID,
        user_message: str,
        embedding_service=None,
        detected_intent: Optional[str] = None,
    ) -> Dict:
        """
        Get relevant prompts for building chat context.

        Selection order:
          1. system: always use the default system prompt.
          2. assistant: intent_exact match (by detected_intent) → semantic fallback.

        Returns dict:
          system_prompts:      list[PromptTemplate]
          assistant_prompts:   list[PromptTemplate]
          match_info: {
            applied_system_prompt_id: str | None,
            applied_assistant_prompt_id: str | None,
            match_reason: 'default_system' | 'intent_exact' | 'semantic_fallback' | None,
            match_score: float | None,
          }
        """
        res: Dict = {
            "system_prompts": [],
            "assistant_prompts": [],
            "match_info": {
                "applied_system_prompt_id": None,
                "applied_assistant_prompt_id": None,
                "match_reason": None,
                "match_score": None,
            },
        }

        # --- Step 1: System prompt (always default) ---
        default_system = await PromptTemplateService.get_default_template(
            db, organization_id, type="system"
        )
        if default_system:
            res["system_prompts"].append(default_system)
            res["match_info"]["applied_system_prompt_id"] = str(default_system.id)
            res["match_info"]["match_reason"] = "default_system"

        # --- Step 2: Assistant prompt - try intent_exact first ---
        assistant_prompt: Optional[PromptTemplate] = None
        match_reason: Optional[str] = None
        match_score: Optional[float] = None

        if detected_intent:
            assistant_prompt = await PromptTemplateService.find_by_intent(
                db, organization_id, intent=detected_intent, type="assistant"
            )
            if assistant_prompt:
                match_reason = "intent_exact"

        # --- Step 3: Semantic fallback ---
        if not assistant_prompt and embedding_service:
            try:
                embeddings = await embedding_service.embed_texts([user_message])
                if embeddings:
                    query_embedding = embeddings[0]

                    semantic_results = await PromptTemplateService.find_relevant_prompts(
                        db, organization_id, query_embedding, type="assistant", limit=1
                    )
                    if semantic_results:
                        assistant_prompt = semantic_results[0]
                        match_reason = "semantic_fallback"
            except Exception as e:
                print(f"Semantic prompt search error: {e}")

        if assistant_prompt:
            res["assistant_prompts"].append(assistant_prompt)
            res["match_info"]["applied_assistant_prompt_id"] = str(assistant_prompt.id)
            if res["match_info"]["match_reason"] and match_reason:
                # Keep the most specific reason; assistant overrides only if system wasn't already set
                res["match_info"]["match_reason"] = match_reason
            elif match_reason:
                res["match_info"]["match_reason"] = match_reason
            res["match_info"]["match_score"] = match_score

        return res

