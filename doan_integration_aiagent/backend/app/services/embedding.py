"""Embedding Service - Generate embeddings for products and documents

Simplified service that uses the primary embedding API key from database.
No fallback - raises error directly if API fails.
"""
from typing import List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.utils.openai_compat_url import normalize_openai_sdk_base_url
from app.utils.openai_httpx import get_shared_openai_compatible_http_client
from app.utils.external_ai_providers import CLOUDFLARE_DEFAULT_EMBEDDING, external_ai_base_url

# Phải khớp migration pgvector: products.embedding / kb_documents = vector(768)
STORED_VECTOR_DIMENSIONS = 768


def _coerce_embedding_vector(vec: List[float], target: int = STORED_VECTOR_DIMENSIONS) -> List[float]:
    """Cắt hoặc pad vector về đúng kích thước cột DB (tránh asyncpg DataError)."""
    if len(vec) == target:
        return vec
    if len(vec) > target:
        return vec[:target]
    return vec + [0.0] * (target - len(vec))


def _resolve_embedding_model_id(provider: str, model_name: Optional[str]) -> str:
    """
    Embedding endpoints reject chat/completion model IDs (often HTTP 404).
    If the stored model_name is clearly for chat, use the provider default embedding model.
    """
    mn = (model_name or "").strip()
    ml = mn.lower()

    if provider == "openai":
        # Accept OpenAI embedding IDs and common local OpenAI-compatible IDs
        # such as "nomic-embed-text" (Ollama), bge-* embed models, etc.
        if ml and (
            "embedding" in ml
            or "embed" in ml
            or ml.startswith("text-embedding")
        ):
            return mn
        return "text-embedding-3-small"

    if provider == "deepseek":
        if ml and "embedding" in ml:
            return mn
        return "deepseek-embedding"

    if provider == "cloudflare":
        return mn or CLOUDFLARE_DEFAULT_EMBEDDING

    if provider == "gemini":
        if ml and "embedding" in ml:
            return mn if mn.startswith("models/") else f"models/{mn}"
        return "models/text-embedding-004"

    raise ValueError(f"Unsupported provider: {provider}")


def _openai_embedding_create_kwargs(model_id: str) -> dict:
    """text-embedding-3-* hỗ trợ dimensions=768; large mặc định 3072 nếu không truyền — trùng lỗi DB vector(768)."""
    ml = model_id.lower()
    if "text-embedding-3" in ml:
        return {"dimensions": STORED_VECTOR_DIMENSIONS}
    return {}


class EmbeddingService:
    """Embedding service using primary key from database"""
    
    def __init__(
        self,
        provider: str,
        api_key: str,
        base_url: Optional[str] = None,
        model_name: Optional[str] = None,
    ):
        self.provider = provider
        self.api_key = api_key
        self.base_url = base_url
        self.model_name = model_name
        self._dimensions = STORED_VECTOR_DIMENSIONS

        # Initialize client based on provider
        self._init_client()
    
    def _init_client(self):
        """Initialize the appropriate client based on provider"""
        if self.provider in {"openai", "cloudflare"}:
            from openai import AsyncOpenAI
            resolved_base = (
                external_ai_base_url("cloudflare", self.base_url)
                if self.provider == "cloudflare" else normalize_openai_sdk_base_url(self.base_url)
            )
            self.client = AsyncOpenAI(
                api_key=self.api_key,
                base_url=resolved_base,
                http_client=get_shared_openai_compatible_http_client(),
            )
            self._model = _resolve_embedding_model_id(self.provider, self.model_name)

        elif self.provider == "deepseek":
            from openai import AsyncOpenAI
            resolved = normalize_openai_sdk_base_url(self.base_url) if self.base_url else None
            ds_base = resolved or "https://api.deepseek.com/v1"
            self.client = AsyncOpenAI(
                api_key=self.api_key,
                base_url=ds_base,
                http_client=get_shared_openai_compatible_http_client(),
            )
            self._model = _resolve_embedding_model_id("deepseek", self.model_name)

        elif self.provider == "gemini":
            import google.generativeai as genai
            # Note: Most proxies don't support embedContent, so we use official API
            # base_url is ignored for Gemini embeddings
            genai.configure(api_key=self.api_key)
            self.genai = genai
            self._model = _resolve_embedding_model_id("gemini", self.model_name)
        else:
            raise ValueError(f"Unsupported provider: {self.provider}")
    
    @property
    def dimensions(self) -> int:
        return self._dimensions

    @property
    def resolved_model(self) -> str:
        return self._model
    
    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text"""
        if not text or not text.strip():
            return [0.0] * self.dimensions
        
        if self.provider in {"openai", "cloudflare"}:
            kwargs = {"encoding_format": "float"} if self.provider == "cloudflare" else _openai_embedding_create_kwargs(self._model)
            response = await self.client.embeddings.create(
                model=self._model,
                input=text,
                **kwargs,
            )
            return _coerce_embedding_vector(response.data[0].embedding)

        if self.provider == "deepseek":
            response = await self.client.embeddings.create(
                model=self._model,
                input=text,
            )
            return _coerce_embedding_vector(response.data[0].embedding)

        elif self.provider == "gemini":
            import asyncio
            
            def _embed():
                result = self.genai.embed_content(
                    model=self._model,
                    content=text,
                    task_type="retrieval_document"
                )
                return result['embedding']
            
            loop = asyncio.get_event_loop()
            raw = await loop.run_in_executor(None, _embed)
            return _coerce_embedding_vector(raw)

        raise ValueError(f"Unsupported provider: {self.provider}")
    
    async def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts"""
        if not texts:
            return []
        
        valid_texts = [text if text and text.strip() else " " for text in texts]
        
        if self.provider in {"openai", "cloudflare"}:
            kwargs = {"encoding_format": "float"} if self.provider == "cloudflare" else _openai_embedding_create_kwargs(self._model)
            response = await self.client.embeddings.create(
                model=self._model,
                input=valid_texts,
                **kwargs,
            )
            rows = sorted(response.data, key=lambda item: item.index) if self.provider == "cloudflare" else response.data
            return [_coerce_embedding_vector(item.embedding) for item in rows]

        if self.provider == "deepseek":
            response = await self.client.embeddings.create(
                model=self._model,
                input=valid_texts,
            )
            return [_coerce_embedding_vector(item.embedding) for item in response.data]

        elif self.provider == "gemini":
            import asyncio
            
            def _embed_batch():
                results = []
                for text in valid_texts:
                    result = self.genai.embed_content(
                        model=self._model,
                        content=text,
                        task_type="retrieval_document"
                    )
                    results.append(result['embedding'])
                return results
            
            loop = asyncio.get_event_loop()
            raw_list = await loop.run_in_executor(None, _embed_batch)
            return [_coerce_embedding_vector(v) for v in raw_list]

        raise ValueError(f"Unsupported provider: {self.provider}")
    
    def prepare_product_text(self, name: str, description: str = "") -> str:
        """Prepare product text for embedding"""
        parts = [name]
        if description:
            parts.append(description)
        return " | ".join(parts)


async def get_embedding_service(db: AsyncSession, org_id: UUID) -> EmbeddingService:
    """
    Get EmbeddingService using the same key selection as chat RAG (ApiKeyService.get_primary_embedding_key).
    Raises error if no active API key exists for the org.
    """
    from app.services.api_key_service import ApiKeyService

    key = await ApiKeyService.get_primary_embedding_key(db, org_id, decrypt=True)
    if not key:
        raise ValueError(
            "No API key configured for embedding. "
            "Please add an API key in Settings > API Keys and set it as primary for embedding."
        )

    provider = key.provider.value if hasattr(key.provider, "value") else str(key.provider)

    return EmbeddingService(
        provider=provider,
        api_key=key.key_plain,
        base_url=key.base_url,
        model_name=key.model_name,
    )


# For backwards compatibility - but this should be replaced with get_embedding_service()
async def get_default_embedding_service() -> Optional[EmbeddingService]:
    """
    Get a default embedding service using environment variables.
    This is a fallback for cases where database session is not available.
    """
    from app.config import settings
    
    # Try providers in order
    if settings.GEMINI_API_KEY:
        return EmbeddingService(
            provider="gemini",
            api_key=settings.GEMINI_API_KEY,
            base_url=getattr(settings, 'AI_BASE_URL', None),
        )
    elif settings.OPENAI_API_KEY:
        return EmbeddingService(
            provider="openai",
            api_key=settings.OPENAI_API_KEY,
            base_url=getattr(settings, 'AI_BASE_URL', None),
        )
    elif settings.DEEPSEEK_API_KEY:
        return EmbeddingService(
            provider="deepseek",
            api_key=settings.DEEPSEEK_API_KEY,
            base_url=getattr(settings, 'AI_BASE_URL', None),
        )
    
    return None
