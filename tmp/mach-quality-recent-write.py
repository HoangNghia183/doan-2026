import asyncio, json
from datetime import datetime
from types import SimpleNamespace
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.analytics import QualitySample, record_quality_sample, _quality_window, _quality, _quality_reply_count, _conversation_review
from app.db.database import engine
from app.models import Organization
from app.models.system_log import SystemLog

RELEASE_AT = '2026-12-14T05:34:38+07:00'

async def run():
    async with engine.connect() as connection:
        transaction=await connection.begin()
        try:
            async with AsyncSession(bind=connection, expire_on_commit=False, join_transaction_mode='create_savepoint') as db:
                org=await db.scalar(select(Organization).where(Organization.slug=='mach-mobile-demo').with_for_update())
                assert org is not None
                org.settings={**(org.settings or {}), 'quality_release_at':RELEASE_AT}
                await db.flush()
                actor=SimpleNamespace(id='codex:assisted-release-review')
                added=0
                for row in PLAN:
                    old=await db.scalar(select(SystemLog).where(*_conversation_review(org.id, row['metric']),
                        SystemLog.extra_data['message_id'].as_string()==row['id']))
                    if old:
                        assert old.extra_data['numerator']==row['outcome'], 'Score changed before review'
                        continue
                    await record_quality_sample(QualitySample(metric=row['metric'],source='conversation',
                        samples=1,numerator=row['outcome'],reference=row['reason'],
                        message_id=UUID(row['id']),days=30,quality_window='release'),
                        db=db,org_id=org.id,user=actor)
                    added+=1
                current=await _quality_window(db,org.id,30,'release')
                all_period=await _quality_window(db,org.id,30,'period')
                assert current.start==datetime.fromisoformat(RELEASE_AT)
                print(json.dumps(dict(added=added, release=current.start.isoformat(),
                    current_replies=await _quality_reply_count(db,org.id,current),
                    current={r.metric:[r.numerator,r.samples] for r in await _quality(db,org.id,current)},
                    full={r.metric:[r.numerator,r.samples] for r in await _quality(db,org.id,all_period)})))
            await transaction.commit()
        except BaseException:
            await transaction.rollback()
            raise
    await engine.dispose()

asyncio.run(run())
