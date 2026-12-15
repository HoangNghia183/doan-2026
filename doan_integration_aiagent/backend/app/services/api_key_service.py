"""API Key Management Service"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy import case, nullslast
from typing import Dict, List, Optional, Tuple
import uuid

from app.models import ApiKey
from app.models.api_usage import AIProvider
from app.core.security import api_key_encryption


class ApiKeyService:
    """Manage API keys for AI providers"""

    @staticmethod
    def priority_order(key_type: Optional[str] = None):
        """Use the same order in settings and in model selection."""
        if key_type == "chat":
            primary, priority = ApiKey.is_primary_chat, ApiKey.priority_chat
        elif key_type == "embedding":
            primary, priority = ApiKey.is_primary_embedding, ApiKey.priority_embedding
        else:
            primary = case((ApiKey.model_type == 2, ApiKey.is_primary_embedding), else_=ApiKey.is_primary_chat)
            priority = case((ApiKey.model_type == 2, ApiKey.priority_embedding), else_=ApiKey.priority_chat)
        return (
            primary.desc(),
            priority.nulls_last(),
            ApiKey.created_at.desc(),
            ApiKey.id.asc(),
        )
    
    @staticmethod
    async def create_api_key(
        db: AsyncSession,
        organization_id: uuid.UUID,
        provider: AIProvider,
        api_key_plain: str,
        display_name: Optional[str] = None,
        is_primary: bool = False,
    ) -> ApiKey:
        """
        Create encrypted API key
        
        Args:
            db: Database session
            organization_id: Organization ID
            provider: AI provider (openai, gemini, deepseek)
            api_key_plain: Plain text API key
            display_name: Optional display name
            is_primary: Whether this is the primary key for the provider
        
        Returns:
            Created ApiKey
        """
        # Encrypt the API key
        encrypted_key = api_key_encryption.encrypt(api_key_plain)
        
        # If setting as primary, unset other primary keys for this provider
        if is_primary:
            await ApiKeyService._unset_primary(db, organization_id, provider)
        
        # Create API key record
        api_key = ApiKey(
            organization_id=organization_id,
            provider=provider,
            key_encrypted=encrypted_key,
            display_name=display_name or f"{provider.value} key",
            is_active=True,
            is_primary=is_primary,
        )
        
        db.add(api_key)
        await db.flush()
        return api_key
    
    @staticmethod
    async def get_api_key(
        db: AsyncSession,
        api_key_id: uuid.UUID,
        decrypt: bool = False
    ) -> Optional[ApiKey]:
        """
        Get API key by ID
        
        Args:
            db: Database session
            api_key_id: API Key ID
            decrypt: Whether to decrypt the key
        
        Returns:
            ApiKey or None
        """
        result = await db.execute(
            select(ApiKey).where(ApiKey.id == api_key_id)
        )
        api_key = result.scalar_one_or_none()
        
        if api_key and decrypt:
            # Add decrypted key as attribute (not persisted)
            try:
                api_key.key_plain = api_key_encryption.decrypt(api_key.key_encrypted)
            except Exception:
                # Fallback to plain text for legacy keys
                api_key.key_plain = api_key.key_encrypted
        
        return api_key
    
    @staticmethod
    async def get_primary_key(
        db: AsyncSession,
        organization_id: uuid.UUID,
        provider: AIProvider,
        decrypt: bool = True
    ) -> Optional[ApiKey]:
        """
        Get primary API key for a provider
        
        Args:
            db: Database session
            organization_id: Organization ID
            provider: AI provider
            decrypt: Whether to decrypt the key
        
        Returns:
            Primary ApiKey or None
        """
        result = await db.execute(
            select(ApiKey).where(
                ApiKey.organization_id == organization_id,
                ApiKey.provider == provider,
                ApiKey.is_primary == True,
                ApiKey.is_active == True,
            )
        )
        api_key = result.scalar_one_or_none()
        
        if api_key and decrypt:
            try:
                api_key.key_plain = api_key_encryption.decrypt(api_key.key_encrypted)
            except Exception:
                api_key.key_plain = api_key.key_encrypted
        
        return api_key
    
    @staticmethod
    async def get_primary_chat_key(
        db: AsyncSession,
        organization_id: uuid.UUID,
        decrypt: bool = True
    ) -> Optional[ApiKey]:
        """
        Get primary chat API key for organization (any provider)
        
        This returns the API key marked as is_primary_chat=True,
        which should be used for chat operations.
        
        Args:
            db: Database session
            organization_id: Organization ID
            decrypt: Whether to decrypt the key
        
        Returns:
            Primary chat ApiKey or None
        """
        result = await db.execute(
            select(ApiKey).where(
                ApiKey.organization_id == organization_id,
                ApiKey.is_primary_chat == True,
                ApiKey.is_active == True,
            )
        )
        api_key = result.scalar_one_or_none()
        
        if api_key and decrypt:
            try:
                api_key.key_plain = api_key_encryption.decrypt(api_key.key_encrypted)
            except Exception:
                api_key.key_plain = api_key.key_encrypted
        
        return api_key
    
    @staticmethod
    async def get_primary_embedding_key(
        db: AsyncSession,
        organization_id: uuid.UUID,
        decrypt: bool = True
    ) -> Optional[ApiKey]:
        """
        Get primary embedding API key for organization.
        
        Priority order:
        1. Key marked as is_primary_embedding=True
        2. First active key with model_type=2 (embedding)
        3. First active key (fallback)
        
        Args:
            db: Database session
            organization_id: Organization ID
            decrypt: Whether to decrypt the key
        
        Returns:
            Primary embedding ApiKey or None
        """
        from sqlalchemy import case
        
        # Order by: is_primary_embedding DESC, model_type=2 (embedding) first, then priority
        result = await db.execute(
            select(ApiKey).where(
                ApiKey.organization_id == organization_id,
                ApiKey.is_active == True,
            ).order_by(
                case((ApiKey.is_primary_embedding == True, 0), else_=1),
                case((ApiKey.model_type == 2, 0), else_=1),  # model_type 2 = embedding
                *ApiKeyService.priority_order("embedding"),
            ).limit(1)
        )
        api_key = result.scalar_one_or_none()
        
        if api_key and decrypt:
            try:
                api_key.key_plain = api_key_encryption.decrypt(api_key.key_encrypted)
            except Exception:
                api_key.key_plain = api_key.key_encrypted
        
        return api_key
    
    @staticmethod
    async def get_chat_keys_by_priority(
        db: AsyncSession,
        organization_id: uuid.UUID,
        decrypt: bool = True
    ) -> List[ApiKey]:
        """
        Get all chat API keys ordered by priority for fallback
        
        Returns keys sorted by priority_chat (1 = highest priority).
        Primary key is always first, then by priority.
        
        Args:
            db: Database session
            organization_id: Organization ID
            decrypt: Whether to decrypt keys
        
        Returns:
            List of ApiKeys ordered by priority
        """
        result = await db.execute(
            select(ApiKey).where(
                ApiKey.organization_id == organization_id,
                ApiKey.is_active == True,
                ApiKey.model_type == 1,  # 1 = chat
            ).order_by(*ApiKeyService.priority_order("chat"))
        )
        keys = list(result.scalars().all())
        
        if decrypt:
            for key in keys:
                try:
                    key.key_plain = api_key_encryption.decrypt(key.key_encrypted)
                except Exception:
                    key.key_plain = key.key_encrypted
        
        return keys
    
    @staticmethod
    async def get_embedding_keys_by_priority(
        db: AsyncSession,
        organization_id: uuid.UUID,
        decrypt: bool = True
    ) -> List[ApiKey]:
        """
        Get all embedding API keys ordered by priority for fallback
        
        Returns keys sorted by priority_embedding (1 = highest priority).
        Primary key is always first, then by priority.
        
        Args:
            db: Database session
            organization_id: Organization ID  
            decrypt: Whether to decrypt keys
        
        Returns:
            List of ApiKeys ordered by priority
        """
        result = await db.execute(
            select(ApiKey).where(
                ApiKey.organization_id == organization_id,
                ApiKey.is_active == True,
                ApiKey.model_type == 2,  # 2 = embedding
            ).order_by(*ApiKeyService.priority_order("embedding"))
        )
        keys = list(result.scalars().all())
        
        if decrypt:
            for key in keys:
                try:
                    key.key_plain = api_key_encryption.decrypt(key.key_encrypted)
                except Exception:
                    key.key_plain = key.key_encrypted
        
        return keys
    
    @staticmethod
    async def demote_failed_key(
        db: AsyncSession,
        api_key_id: uuid.UUID,
        key_type: str = "chat"
    ):
        """
        Move a failed key to the end of the priority list
        
        Args:
            db: Database session
            api_key_id: The key that failed
            key_type: "chat" or "embedding"
        """
        api_key = await ApiKeyService.get_api_key(db, api_key_id)
        if not api_key:
            return
        
        # Get max priority for this type
        from sqlalchemy import func
        
        priority_col = ApiKey.priority_chat if key_type == "chat" else ApiKey.priority_embedding
        
        result = await db.execute(
            select(func.max(priority_col)).where(
                ApiKey.organization_id == api_key.organization_id,
                ApiKey.is_active == True,
            )
        )
        max_priority = result.scalar() or 0
        
        # Set this key to max + 1 (lowest priority)
        if key_type == "chat":
            api_key.priority_chat = max_priority + 1
            api_key.is_primary_chat = False
        else:
            api_key.priority_embedding = max_priority + 1
            api_key.is_primary_embedding = False
        
        await db.flush()
    
    @staticmethod
    async def list_api_keys(
        db: AsyncSession,
        organization_id: uuid.UUID,
        provider: Optional[AIProvider] = None,
    ) -> List[ApiKey]:
        """
        List API keys for organization
        
        Args:
            db: Database session
            organization_id: Organization ID
            provider: Optional provider filter
        
        Returns:
            List of ApiKey
        """
        query = select(ApiKey).where(
            ApiKey.organization_id == organization_id
        )
        
        if provider:
            query = query.where(ApiKey.provider == provider)
        
        result = await db.execute(query)
        return list(result.scalars().all())
    
    @staticmethod
    async def update_api_key(
        db: AsyncSession,
        api_key_id: uuid.UUID,
        display_name: Optional[str] = None,
        is_active: Optional[bool] = None,
        is_primary: Optional[bool] = None,
    ) -> Optional[ApiKey]:
        """
        Update API key
        
        Returns:
            Updated ApiKey or None
        """
        api_key = await ApiKeyService.get_api_key(db, api_key_id)
        if not api_key:
            return None
        
        if display_name is not None:
            api_key.display_name = display_name
        
        if is_active is not None:
            api_key.is_active = is_active
        
        if is_primary is not None and is_primary:
            # Unset other primary keys
            await ApiKeyService._unset_primary(
                db,
                api_key.organization_id,
                api_key.provider
            )
            api_key.is_primary = True
        
        await db.flush()
        return api_key
    
    @staticmethod
    async def delete_api_key(
        db: AsyncSession,
        api_key_id: uuid.UUID,
    ) -> bool:
        """
        Delete API key
        
        Returns:
            True if deleted, False if not found
        """
        api_key = await ApiKeyService.get_api_key(db, api_key_id)
        if not api_key:
            return False
        
        await db.delete(api_key)
        await db.flush()
        return True

    @staticmethod
    async def _keys_grouped_by_provider_model_type(
        db: AsyncSession,
        organization_id: uuid.UUID,
    ) -> Dict[Tuple[AIProvider, Optional[int]], List[ApiKey]]:
        """Return all keys for org grouped by (provider, model_type), sorted by priority."""
        result = await db.execute(
            select(ApiKey)
            .where(ApiKey.organization_id == organization_id)
            .order_by(
                ApiKey.provider,
                ApiKey.model_type.nulls_last(),
                case((ApiKey.model_type == 1, 0), else_=1),
                nullslast(ApiKey.priority_chat),
                nullslast(ApiKey.priority_embedding),
                ApiKey.created_at,
            )
        )
        keys = list(result.scalars().all())
        groups: Dict[Tuple[AIProvider, Optional[int]], List[ApiKey]] = {}
        for k in keys:
            mt = getattr(k, "model_type", None)
            if mt is None:
                mt = 1
            pair = (k.provider, mt)
            groups.setdefault(pair, []).append(k)
        return groups

    @staticmethod
    async def copy_keys_from_org(
        db: AsyncSession,
        source_org_id: uuid.UUID,
        target_org_id: uuid.UUID,
    ) -> int:
        """
        Import: copy API keys from source org to target. Only adds keys for (provider, model_type)
        combinations that do not exist at target. Does not overwrite or delete target keys.
        Returns number of keys added.
        """
        source_keys = await ApiKeyService.list_api_keys(db, source_org_id)
        target_keys = await ApiKeyService.list_api_keys(db, target_org_id)
        target_pairs = {
            (k.provider, getattr(k, "model_type", None) or 1)
            for k in target_keys
        }
        added = 0
        for src in source_keys:
            mt = getattr(src, "model_type", None) or 1
            pair = (src.provider, mt)
            if pair in target_pairs:
                continue
            new_key = ApiKey(
                organization_id=target_org_id,
                provider=src.provider,
                display_name=src.display_name,
                model_name=getattr(src, "model_name", None),
                base_url=getattr(src, "base_url", None),
                key_encrypted=src.key_encrypted,
                model_type=mt,
                is_active=src.is_active,
                is_primary=False,
                is_primary_chat=False,
                is_primary_embedding=False,
                priority_chat=getattr(src, "priority_chat", None),
                priority_embedding=getattr(src, "priority_embedding", None),
            )
            db.add(new_key)
            await db.flush()
            target_pairs.add(pair)
            added += 1
        return added

    @staticmethod
    async def sync_keys_from_org(
        db: AsyncSession,
        source_org_id: uuid.UUID,
        target_org_id: uuid.UUID,
    ) -> Tuple[int, int]:
        """
        Sync: for each (provider, model_type) present in both orgs, update target keys from source.
        Extra source keys are copied (added). Extra target keys are left unchanged.
        Returns (updated_count, added_count).
        """
        src_groups = await ApiKeyService._keys_grouped_by_provider_model_type(db, source_org_id)
        tgt_groups = await ApiKeyService._keys_grouped_by_provider_model_type(db, target_org_id)
        common_pairs = set(src_groups.keys()) & set(tgt_groups.keys())
        updated = 0
        added = 0
        for pair in common_pairs:
            src_list = src_groups[pair]
            tgt_list = tgt_groups[pair]
            for i in range(min(len(src_list), len(tgt_list))):
                s, t = src_list[i], tgt_list[i]
                t.display_name = s.display_name
                t.model_name = getattr(s, "model_name", None)
                t.base_url = getattr(s, "base_url", None)
                t.key_encrypted = s.key_encrypted
                t.is_active = s.is_active
                t.is_primary_chat = getattr(s, "is_primary_chat", False)
                t.is_primary_embedding = getattr(s, "is_primary_embedding", False)
                t.priority_chat = getattr(s, "priority_chat", None)
                t.priority_embedding = getattr(s, "priority_embedding", None)
                updated += 1
            for i in range(len(tgt_list), len(src_list)):
                s = src_list[i]
                new_key = ApiKey(
                    organization_id=target_org_id,
                    provider=s.provider,
                    display_name=s.display_name,
                    model_name=getattr(s, "model_name", None),
                    base_url=getattr(s, "base_url", None),
                    key_encrypted=s.key_encrypted,
                    model_type=getattr(s, "model_type", None) or 1,
                    is_active=s.is_active,
                    is_primary=False,
                    is_primary_chat=False,
                    is_primary_embedding=False,
                    priority_chat=getattr(s, "priority_chat", None),
                    priority_embedding=getattr(s, "priority_embedding", None),
                )
                db.add(new_key)
                await db.flush()
                added += 1
        for pair in set(src_groups.keys()) - set(tgt_groups.keys()):
            for s in src_groups[pair]:
                new_key = ApiKey(
                    organization_id=target_org_id,
                    provider=s.provider,
                    display_name=s.display_name,
                    model_name=getattr(s, "model_name", None),
                    base_url=getattr(s, "base_url", None),
                    key_encrypted=s.key_encrypted,
                    model_type=getattr(s, "model_type", None) or 1,
                    is_active=s.is_active,
                    is_primary=False,
                    is_primary_chat=False,
                    is_primary_embedding=False,
                    priority_chat=getattr(s, "priority_chat", None),
                    priority_embedding=getattr(s, "priority_embedding", None),
                )
                db.add(new_key)
                await db.flush()
                added += 1
        return (updated, added)
    
    @staticmethod
    async def _unset_primary(
        db: AsyncSession,
        organization_id: uuid.UUID,
        provider: AIProvider,
    ):
        """Unset primary flag for all keys of a provider"""
        result = await db.execute(
            select(ApiKey).where(
                ApiKey.organization_id == organization_id,
                ApiKey.provider == provider,
                ApiKey.is_primary == True,
            )
        )
        keys = result.scalars().all()
        
        for key in keys:
            key.is_primary = False
        
        await db.flush()
