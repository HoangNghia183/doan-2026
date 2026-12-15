import asyncio, json
from uuid import UUID
from types import SimpleNamespace
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.v1.analytics import QualitySample, record_quality_sample, _period, _quality, _conversation_review
from app.db.database import engine
from app.models import Organization
from app.models.system_log import SystemLog

async def run():
    async with engine.connect() as connection:
        transaction = await connection.begin()
        try:
            async with AsyncSession(bind=connection, expire_on_commit=False, join_transaction_mode='create_savepoint') as db:
                org = await db.scalar(select(Organization).where(Organization.slug == 'mach-mobile-demo'))
                if org is None: raise RuntimeError('Tenant not found')
                actor = SimpleNamespace(id='codex:assisted-conversation-review')
                before = {r.metric:(r.numerator,r.samples) for r in await _quality(db,org.id,_period(30)) if r.source=='conversation'}
                checked = 0
                created = 0
                revised = 0
                for row in PLAN:
                    metric = row['metric']
                    old = await db.scalar(select(SystemLog).where(*_conversation_review(org.id,metric),
                        SystemLog.extra_data['message_id'].as_string() == row['id']))
                    if (old is not None) != row['had_grade']:
                        raise RuntimeError('Review set changed after evidence extraction; refusing partial scoring')
                    if old and old.extra_data['numerator'] != row['old_grade']:
                        raise RuntimeError('A reviewed score changed after evidence extraction')
                    if old is None: created += 1
                    else:
                        checked += 1
                        revised += int(old.extra_data['numerator'] != row['outcome'])
                    await record_quality_sample(QualitySample(metric=metric,source='conversation',samples=1,
                        numerator=row['outcome'],reference=row['reason'],message_id=UUID(row['id']),days=30),
                        db=db,org_id=org.id,user=actor)
                after = {r.metric:(r.numerator,r.samples) for r in await _quality(db,org.id,_period(30)) if r.source=='conversation'}
            await transaction.commit()
        except BaseException:
            await transaction.rollback()
            raise
        print(json.dumps(dict(new=created,rechecked=checked,changed=revised,distinct=len({r['id'] for r in PLAN}),
              before=before,after=after),ensure_ascii=True))
    await engine.dispose()

asyncio.run(run())
