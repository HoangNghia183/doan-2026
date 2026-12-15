import asyncio
from datetime import datetime, timezone
from secrets import token_hex
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock, patch
from fastapi import HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.chat import StorefrontEvent, save_storefront_event, get_guest_history, get_conversation_history, manager
from app.api.v1.conversations import get_conversation
from app.db.database import engine
from app.models import Organization, Conversation, User
from app.models.user import UserRole
from app.services.conversation_service import ConversationService
from app.services.notification_service import NotificationService

async def main():
    async with engine.connect() as connection:
        outer = await connection.begin()
        async with AsyncSession(bind=connection, join_transaction_mode='create_savepoint', expire_on_commit=False) as db:
            key = token_hex(24)
            org = Organization(slug='smoke-'+uuid4().hex, name='Storefront smoke test',
                               settings={'storefront_checkout': True},
                               product_sync_config={'auth': {'type': 'bearer', 'value': key}})
            db.add(org)
            await db.flush()
            auth = 'Bearer ' + key
            request = Request({'type': 'http', 'headers': []})
            detail = {'customer': 'Camera advice', 'assistant': 'Storefront recommendation'}
            guest_id = str(uuid4())
            def event(guest_id, **extra):
                return StorefrontEvent(event_id=token_hex(16), guest_id=guest_id,
                                       created_at=datetime.now(timezone.utc), detail=detail, **extra)
            with patch.object(manager, 'broadcast_to_conversation', new_callable=AsyncMock) as broadcasts, \
                    patch.object(NotificationService, 'notify_new_message', new_callable=AsyncMock) as notifications:
                first = event(guest_id, event='turn')
                await save_storefront_event(org.slug, first, auth, db)
                await save_storefront_event(org.slug, first, auth, db)
                await save_storefront_event(org.slug, event(guest_id, event='turn'), auth, db)
                conversations = list((await db.scalars(select(Conversation).where(
                    Conversation.organization_id == org.id, Conversation.guest_id == guest_id))).all())
                assert len(conversations) == 1 and conversations[0].customer_id is None
                guest_history = await get_guest_history(request, guest_id, org.slug, db)
                assert len(guest_history.messages) == 4
                assert guest_history.messages[0].content == 'Camera advice'
                assert notifications.await_count == 2

                contact = {'recipient_name': 'Demo Recipient', 'phone': '+84901001005', 'address': 'Demo delivery address'}
                try:
                    await save_storefront_event(org.slug, event(guest_id, event='cod_created', order_id='MM-TEST',
                        order_contact=contact), auth, db)
                except HTTPException as exc:
                    assert exc.status_code == 422
                else:
                    raise AssertionError('Guest must not receive an order contact')

                customer_thread = await ConversationService.create_conversation(db, org.id, guest_id='storefront:mach-customer-1')
                ordered = event(customer_thread.guest_id, conversation_id=customer_thread.id,
                    event='cod_created', order_id='MM-TEST', order_contact=contact)
                await save_storefront_event(org.slug, ordered, auth, db)
                await save_storefront_event(org.slug, ordered, auth, db)
                tenant_admin = SimpleNamespace(role=UserRole.TENANT_ADMIN)
                detail_page = await get_conversation(str(customer_thread.id), request, db, org.id, tenant_admin)
                assert len(detail_page.messages) == 2
                assert detail_page.messages[-1].extra_data['order_contact'] == {'order_id': 'MM-TEST', **contact}
                assert 'order_contact' not in detail_page.messages[0].extra_data
                staff = User(email=uuid4().hex+'@example.test', password_hash='fixture', organization_id=org.id, role=UserRole.STAFF)
                db.add(staff)
                await db.flush()
                try:
                    await get_conversation(str(customer_thread.id), request, db, org.id, staff)
                except HTTPException as exc:
                    assert exc.status_code == 404
                else:
                    raise AssertionError('Unassigned staff must not read contact details')
                customer_thread.assigned_staff_id = staff.id
                await db.flush()
                assigned = await get_conversation(str(customer_thread.id), request, db, org.id, staff)
                assert assigned.messages[-1].extra_data['order_contact']['phone'] == contact['phone']
                no_contact = await get_conversation_history(str(customer_thread.id), db, org.id)
                assert all('order_contact' not in (message.metadata or {}) for message in no_contact.messages)
                assert all('order_contact' not in (call.args[1]['message']['metadata'] or {})
                           for call in broadcasts.await_args_list)
                print('Guest history, repeat delivery, staff permission and PII separation verified.')
        await outer.rollback()
    await engine.dispose()

asyncio.run(main())
