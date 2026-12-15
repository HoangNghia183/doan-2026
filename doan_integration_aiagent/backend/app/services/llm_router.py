"""LLM Router Service - Routes requests to different AI providers"""
from typing import Dict, List, Optional
from openai import AsyncOpenAI
import google.generativeai as genai
from google.generativeai import GenerativeModel

from app.models.api_usage import AIProvider
from app.utils.openai_compat_url import normalize_openai_sdk_base_url
from app.utils.openai_httpx import get_shared_openai_compatible_http_client
from app.utils.external_ai_providers import EXTERNAL_AI_PROVIDERS, external_ai_base_url


def _gemini_token_usage(response) -> Dict[str, int]:
    usage = getattr(response, "usage_metadata", None)
    return {
        "tokens_input": getattr(usage, "prompt_token_count", 0) or 0,
        "tokens_output": getattr(usage, "candidates_token_count", 0) or 0,
    }



def get_provider_from_model(model: str) -> Optional[AIProvider]:
    """
    Dynamically detect provider from model name pattern.
    No hardcoding - supports any model from the provider.
    """
    model_lower = model.lower()
    if model_lower.startswith(("@cf/", "@hf/")):
        return AIProvider.CLOUDFLARE
    
    # OpenAI models: gpt-*, o1-*, o3-*, chatgpt-*, text-*, etc.
    if any(model_lower.startswith(prefix) for prefix in ["gpt-", "o1", "o3", "chatgpt-", "text-"]):
        return AIProvider.OPENAI
    
    # Gemini models: gemini-*
    if model_lower.startswith("gemini"):
        return AIProvider.GEMINI
    
    # DeepSeek models: deepseek-*
    if model_lower.startswith("deepseek"):
        return AIProvider.DEEPSEEK
    
    return None


class LLMResponse:
    """Standardized LLM response"""
    
    def __init__(
        self,
        content: str,
        model: str,
        tokens_input: int,
        tokens_output: int,
        cost_usd: float,
        metadata: Optional[Dict] = None
    ):
        self.content = content
        self.model = model
        self.tokens_input = tokens_input
        self.tokens_output = tokens_output
        self.cost_usd = cost_usd
        self.metadata = metadata or {}


class LLMRouter:
    """Routes LLM requests to appropriate providers"""
    
    def __init__(self):
        self.openai_clients: Dict[str, AsyncOpenAI] = {}
        self.gemini_models: Dict[str, GenerativeModel] = {}
        self.deepseek_clients: Dict[str, AsyncOpenAI] = {}
    
    def _get_openai_client(self, api_key: str, base_url: Optional[str] = None) -> AsyncOpenAI:
        """Get or create OpenAI client with optional custom base_url (OpenAI-compatible /v1 root)."""
        resolved = normalize_openai_sdk_base_url(base_url) if base_url else None
        cache_key = f"{api_key}:{resolved or 'default'}"
        if cache_key not in self.openai_clients:
            self.openai_clients[cache_key] = AsyncOpenAI(
                api_key=api_key,
                base_url=resolved,
                http_client=get_shared_openai_compatible_http_client(),
            )
        return self.openai_clients[cache_key]
    
    def _get_gemini_model(self, model: str, api_key: str) -> GenerativeModel:
        """Get or create Gemini model"""
        key = f"{model}:{api_key}"
        if key not in self.gemini_models:
            genai.configure(api_key=api_key)
            self.gemini_models[key] = GenerativeModel(model)
        return self.gemini_models[key]
    
    def _get_deepseek_client(self, api_key: str) -> AsyncOpenAI:
        """Get or create DeepSeek client (OpenAI compatible)"""
        if api_key not in self.deepseek_clients:
            self.deepseek_clients[api_key] = AsyncOpenAI(
                api_key=api_key,
                base_url="https://api.deepseek.com/v1",
                http_client=get_shared_openai_compatible_http_client(),
            )
        return self.deepseek_clients[api_key]
    
    async def generate(
        self,
        model: str,
        messages: List[Dict[str, str]],
        api_key: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        provider: Optional[str] = None,  # Provider from database (preferred)
        base_url: Optional[str] = None,  # Custom base URL per API key
    ) -> LLMResponse:
        """
        Generate response from LLM
        
        Args:
            model: Model name (e.g., "gpt-4o", "gemini-1.5-pro")
            messages: List of messages [{"role": "user", "content": "..."}]
            api_key: Decrypted API key for the provider
            temperature: Response randomness (0-2)
            max_tokens: Maximum tokens to generate
            provider: Provider from database (openai/gemini/deepseek) - if provided, used directly
        
        Returns:
            LLMResponse with content, tokens, and cost
        """
        # Use provider from database if given, otherwise detect from model name
        resolved_provider = None
        
        if provider:
            # Provider from database takes priority
            provider_str = provider.value if hasattr(provider, 'value') else str(provider).lower()
            try:
                resolved_provider = AIProvider(provider_str)
            except ValueError:
                pass
        
        if not resolved_provider:
            # Fallback to model name detection
            resolved_provider = get_provider_from_model(model)
        
        if not resolved_provider:
            raise ValueError(f"Cannot determine provider for model: {model}. Provide 'provider' parameter or use known model name patterns.")
        
        if resolved_provider == AIProvider.OPENAI:
            return await self._call_openai(model, messages, api_key, temperature, max_tokens, base_url)
        elif resolved_provider == AIProvider.GEMINI:
            return await self._call_gemini(model, messages, api_key, temperature, max_tokens)
        elif resolved_provider == AIProvider.DEEPSEEK:
            return await self._call_deepseek(model, messages, api_key, temperature, max_tokens, base_url)
        elif resolved_provider.value in EXTERNAL_AI_PROVIDERS:
            return await self._call_openai(
                model, messages, api_key, temperature, max_tokens,
                external_ai_base_url(resolved_provider.value, base_url),
                legacy_token_limit=True,
            )
        else:
            raise ValueError(f"Unsupported provider: {resolved_provider}")
    
    async def _call_openai(
        self,
        model: str,
        messages: List[Dict[str, str]],
        api_key: str,
        temperature: float,
        max_tokens: Optional[int],
        base_url: Optional[str] = None,
        *,
        legacy_token_limit: bool = False,
    ) -> LLMResponse:
        """Call OpenAI API (or OpenAI-compatible API with custom base_url).

        Passes ``max_completion_tokens`` (preferred by OpenAI SDK ≥ 1.x) and
        also falls back to ``max_tokens`` for older / OpenAI-compatible hosts.
        When ``max_tokens`` is None the model decides its own stopping point.
        """
        client = self._get_openai_client(api_key, base_url)

        kwargs: Dict = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
        }
        if max_tokens is not None:
            kwargs["max_tokens" if legacy_token_limit else "max_completion_tokens"] = max_tokens

        try:
            response = await client.chat.completions.create(**kwargs)
        except TypeError:
            # Older SDK / OpenAI-compatible backends may not support
            # `max_completion_tokens`.
            if max_tokens is not None:
                kwargs.pop("max_completion_tokens", None)
                kwargs["max_tokens"] = max_tokens
            response = await client.chat.completions.create(**kwargs)

        finish_reason = response.choices[0].finish_reason
        tokens_input = getattr(response.usage, "prompt_tokens", 0) or 0
        tokens_output = getattr(response.usage, "completion_tokens", 0) or 0
        if finish_reason == "length":
            import logging as _logging
            _logging.getLogger(__name__).warning(
                "LLM response cut by length limit (max_tokens=%s, prompt=%s, completion=%s). "
                "Consider raising or removing max_tokens.",
                max_tokens,
                tokens_input,
                tokens_output,
            )

        return LLMResponse(
            content=response.choices[0].message.content or "",
            model=model,
            tokens_input=tokens_input,
            tokens_output=tokens_output,
            cost_usd=0.0,
            metadata={"finish_reason": finish_reason},
        )
    
    async def _call_gemini(
        self,
        model: str,
        messages: List[Dict[str, str]],
        api_key: str,
        temperature: float,
        max_tokens: Optional[int]
    ) -> LLMResponse:
        """Call Google Gemini API"""
        gemini_model = self._get_gemini_model(model, api_key)
        
        # Convert OpenAI format to Gemini format
        gemini_messages = self._convert_to_gemini_format(messages)
        
        generation_config = {
            "temperature": temperature,
        }
        if max_tokens:
            generation_config["max_output_tokens"] = max_tokens
        
        response = await gemini_model.generate_content_async(
            gemini_messages,
            generation_config=generation_config
        )
        
        return LLMResponse(
            content=response.text,
            model=model,
            cost_usd=0.0,
            **_gemini_token_usage(response),
        )
    
    async def _call_deepseek(
        self,
        model: str,
        messages: List[Dict[str, str]],
        api_key: str,
        temperature: float,
        max_tokens: Optional[int],
        base_url: Optional[str] = None,
    ) -> LLMResponse:
        """Call DeepSeek API (OpenAI compatible) - uses custom base_url if provided"""
        _ds = normalize_openai_sdk_base_url(base_url) if (base_url and str(base_url).strip()) else None
        actual_base_url = _ds or "https://api.deepseek.com/v1"
        client = self._get_openai_client(api_key, actual_base_url)
        
        response = await client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        
        tokens_input = response.usage.prompt_tokens
        tokens_output = response.usage.completion_tokens
        cost = 0.0  # Cost tracking can be added via database config
        
        return LLMResponse(
            content=response.choices[0].message.content,
            model=model,
            tokens_input=tokens_input,
            tokens_output=tokens_output,
            cost_usd=cost,
            metadata={"finish_reason": response.choices[0].finish_reason}
        )
    
    def _convert_to_gemini_format(self, messages: List[Dict[str, str]]) -> List[str]:
        """Convert OpenAI message format to Gemini format"""
        # Gemini expects simple text prompts or parts
        # For now, concatenate all messages
        return "\n\n".join([f"{msg['role']}: {msg['content']}" for msg in messages])
    
    async def generate_stream(
        self,
        model: str,
        messages: List[Dict[str, str]],
        api_key: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        provider: Optional[str] = None,
        base_url: Optional[str] = None,
    ):
        """
        Generate streaming response from LLM
        
        Yields chunks of text as they arrive from the provider.
        Final yield contains usage metadata.
        """
        from typing import AsyncGenerator
        
        # Resolve provider
        resolved_provider = None
        if provider:
            provider_str = provider.value if hasattr(provider, 'value') else str(provider).lower()
            try:
                resolved_provider = AIProvider(provider_str)
            except ValueError:
                pass
        
        if not resolved_provider:
            resolved_provider = get_provider_from_model(model)
        
        if not resolved_provider:
            raise ValueError(f"Cannot determine provider for model: {model}")
        
        if resolved_provider == AIProvider.OPENAI:
            async for chunk in self._stream_openai(model, messages, api_key, temperature, max_tokens, base_url):
                yield chunk
        elif resolved_provider == AIProvider.GEMINI:
            async for chunk in self._stream_gemini(model, messages, api_key, temperature, max_tokens):
                yield chunk
        elif resolved_provider == AIProvider.DEEPSEEK:
            _ds = normalize_openai_sdk_base_url(base_url) if (base_url and str(base_url).strip()) else None
            actual_base_url = _ds or "https://api.deepseek.com/v1"
            async for chunk in self._stream_openai(model, messages, api_key, temperature, max_tokens, actual_base_url):
                yield chunk
        elif resolved_provider.value in EXTERNAL_AI_PROVIDERS:
            async for chunk in self._stream_openai(
                model, messages, api_key, temperature, max_tokens,
                external_ai_base_url(resolved_provider.value, base_url),
                legacy_token_limit=True,
                include_stream_options=False,
            ):
                yield chunk
        else:
            raise ValueError(f"Unsupported provider for streaming: {resolved_provider}")
    
    async def _stream_openai(
        self,
        model: str,
        messages: List[Dict[str, str]],
        api_key: str,
        temperature: float,
        max_tokens: Optional[int],
        base_url: Optional[str] = None,
        *,
        legacy_token_limit: bool = False,
        include_stream_options: bool = True,
    ):
        """Stream response from OpenAI/OpenAI-compatible API."""
        client = self._get_openai_client(api_key, base_url)

        kwargs: Dict = dict(
            model=model,
            messages=messages,
            temperature=temperature,
            stream=True,
        )
        if max_tokens is not None:
            kwargs["max_tokens" if legacy_token_limit else "max_completion_tokens"] = max_tokens
        try:
            stream_options = {"stream_options": {"include_usage": True}} if include_stream_options else {}
            stream = await client.chat.completions.create(**kwargs, **stream_options)
        except TypeError:
            # Older SDK / compat APIs: fall back to max_tokens and no stream_options
            if max_tokens is not None:
                kwargs.pop("max_completion_tokens", None)
                kwargs["max_tokens"] = max_tokens
            stream = await client.chat.completions.create(**kwargs)

        usage_emitted = False
        async for chunk in stream:
            if chunk.choices and len(chunk.choices) > 0:
                delta = chunk.choices[0].delta
                if delta and getattr(delta, "content", None):
                    yield {"type": "content", "text": delta.content}
            use = getattr(chunk, "usage", None)
            if use is None:
                groq_metadata = getattr(chunk, "x_groq", None)
                groq_usage = groq_metadata.get("usage") if isinstance(groq_metadata, dict) else None
                if isinstance(groq_usage, dict):
                    use = groq_usage
            if use is not None:
                usage_emitted = True
                yield {
                    "type": "done",
                    "usage": {
                        "tokens_input": (use.get("prompt_tokens") if isinstance(use, dict) else use.prompt_tokens) or 0,
                        "tokens_output": (use.get("completion_tokens") if isinstance(use, dict) else use.completion_tokens) or 0,
                    },
                }
        if not usage_emitted:
            yield {"type": "done", "usage": {"tokens_input": 0, "tokens_output": 0}}
    
    async def _stream_gemini(
        self,
        model: str,
        messages: List[Dict[str, str]],
        api_key: str,
        temperature: float,
        max_tokens: Optional[int],
    ):
        """Stream response from Gemini API"""
        gemini_model = self._get_gemini_model(model, api_key)
        gemini_messages = self._convert_to_gemini_format(messages)
        
        generation_config = {"temperature": temperature}
        if max_tokens:
            generation_config["max_output_tokens"] = max_tokens
        
        response = await gemini_model.generate_content_async(
            gemini_messages,
            generation_config=generation_config,
            stream=True,
        )
        
        async for chunk in response:
            if chunk.text:
                yield {"type": "content", "text": chunk.text}
        
        yield {"type": "done", "usage": _gemini_token_usage(response)}


    async def chat_completion(
        self,
        provider: str,
        api_key: str,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        base_url: Optional[str] = None,
    ) -> LLMResponse:
        """
        Alias for generate() with explicit provider parameter.
        Used by staff_chat and admin_chat endpoints.
        """
        return await self.generate(
            model=model,
            messages=messages,
            api_key=api_key,
            temperature=temperature,
            max_tokens=max_tokens,
            provider=provider,
            base_url=base_url,
        )


# Singleton instance
llm_router = LLMRouter()

