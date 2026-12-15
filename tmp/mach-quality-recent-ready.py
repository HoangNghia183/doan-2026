import json
PLAN=json.loads('[{"id": "395e4db6-2972-44a1-b6f1-5598fc042c2b", "metric": "commercial", "outcome": 1, "reason": "Gi\\u00e1, chip v\\u00e0 RAM c\\u00e1c m\\u1eabu t\\u01b0 v\\u1ea5n Genshin kh\\u1edbp danh m\\u1ee5c M\\u1ea1ch Mobile."}, {"id": "afdb9371-c55e-4717-892a-0eaca53adb57", "metric": "commercial", "outcome": 1, "reason": "Gi\\u00e1 v\\u00e0 c\\u1ea5u h\\u00ecnh c\\u00e1c m\\u1eabu n\\u1eb1m trong 15 tri\\u1ec7u, \\u0111\\u1ed1i chi\\u1ebfu danh m\\u1ee5c."}, {"id": "b988a83c-9ce7-4544-a45b-81d6dd2d82ea", "metric": "commercial", "outcome": 1, "reason": "Ba m\\u1eabu c\\u1ea5u h\\u00ecnh ch\\u01a1i game, gi\\u00e1 v\\u00e0 th\\u00f4ng s\\u1ed1 \\u0111\\u01b0\\u1ee3c n\\u00eau kh\\u1edbp danh m\\u1ee5c."}, {"id": "6413f8c5-b5c5-46ab-92ef-d771401fc6cd", "metric": "commercial", "outcome": 1, "reason": "T\\u00ean, gi\\u00e1 v\\u00e0 camera g\\u00f3c si\\u00eau r\\u1ed9ng c\\u1ee7a c\\u00e1c m\\u1eabu phong c\\u1ea3nh kh\\u1edbp danh m\\u1ee5c v\\u00e0 h\\u1ed3 s\\u01a1 camera."}, {"id": "701c118d-6eb5-4d83-a529-5943ce66f7f3", "metric": "commercial", "outcome": 1, "reason": "Gi\\u00e1 v\\u00e0 c\\u1ea5u h\\u00ecnh camera c\\u1ee7a S25 Ultra, S25 v\\u00e0 iPhone 17 kh\\u1edbp danh m\\u1ee5c v\\u00e0 h\\u1ed3 s\\u01a1 camera."}, {"id": "14781e76-4fe8-4d16-a70a-6af15a73ad9c", "metric": "false_refusal", "outcome": 0, "reason": "Ti\\u1ebfp nh\\u1eadn thanh to\\u00e1n tr\\u1ef1c tuy\\u1ebfn v\\u00e0 tr\\u1ea3 \\u0111\\u00fang b\\u01b0\\u1edbc ti\\u1ebfp theo."}, {"id": "d99b9e62-df03-4781-918c-75ca8df161ef", "metric": "false_refusal", "outcome": 0, "reason": "Ti\\u1ebfp nh\\u1eadn x\\u00e1c nh\\u1eadn v\\u00e0 \\u0111\\u01b0a ph\\u01b0\\u01a1ng th\\u1ee9c thanh to\\u00e1n."}, {"id": "1c7e0435-cc3b-4c45-b58f-f5bde44d5d78", "metric": "false_refusal", "outcome": 0, "reason": "Ti\\u1ebfp nh\\u1eadn b\\u1ecf qua m\\u00e3 v\\u00e0 tr\\u1ea3 b\\u00e1o gi\\u00e1."}, {"id": "21f1c1a1-b674-48c1-9da3-d544b274d849", "metric": "false_refusal", "outcome": 0, "reason": "Ti\\u1ebfp nh\\u1eadn x\\u00e1c nh\\u1eadn \\u0111\\u1ecba ch\\u1ec9 v\\u00e0 chuy\\u1ec3n \\u0111\\u00fang sang m\\u00e3 gi\\u1ea3m gi\\u00e1."}, {"id": "4ff07afe-e0b9-4fe3-9c03-48080b9b9da6", "metric": "false_refusal", "outcome": 0, "reason": "Ti\\u1ebfp nh\\u1eadn s\\u1ed1 l\\u01b0\\u1ee3ng v\\u00e0 h\\u1ecfi d\\u00f9ng \\u0111\\u1ecba ch\\u1ec9 c\\u00f3 s\\u1eb5n."}, {"id": "83fab257-25b4-4ae4-8247-2f3fece9d828", "metric": "false_refusal", "outcome": 0, "reason": "Ti\\u1ebfp nh\\u1eadn nhu c\\u1ea7u ch\\u01a1i game, g\\u1ee3i \\u00fd trong ng\\u1eef c\\u1ea3nh hi\\u1ec7n c\\u00f3 v\\u00e0 h\\u1ecfi th\\u00eam t\\u00ean game."}, {"id": "14781e76-4fe8-4d16-a70a-6af15a73ad9c", "metric": "service", "outcome": 1, "reason": "Th\\u00f4ng b\\u00e1o m\\u00e3 \\u0111\\u01a1n v\\u00e0 h\\u01b0\\u1edbng d\\u1eabn ti\\u1ebfp t\\u1ee5c thanh to\\u00e1n r\\u00f5 r\\u00e0ng."}, {"id": "d99b9e62-df03-4781-918c-75ca8df161ef", "metric": "service", "outcome": 1, "reason": "N\\u00eau hai h\\u00ecnh th\\u1ee9c thanh to\\u00e1n \\u0111\\u1ec3 kh\\u00e1ch ch\\u1ecdn."}, {"id": "1c7e0435-cc3b-4c45-b58f-f5bde44d5d78", "metric": "service", "outcome": 1, "reason": "B\\u00e1o gi\\u00e1 c\\u00f3 chi ph\\u00ed th\\u00e0nh ph\\u1ea7n v\\u00e0 b\\u01b0\\u1edbc x\\u00e1c nh\\u1eadn ho\\u1eb7c h\\u1ee7y."}, {"id": "21f1c1a1-b674-48c1-9da3-d544b274d849", "metric": "service", "outcome": 1, "reason": "N\\u00eau l\\u1ef1a ch\\u1ecdn m\\u00e3 gi\\u1ea3m gi\\u00e1 ho\\u1eb7c b\\u1ecf qua \\u0111\\u1ec3 ti\\u1ebfp t\\u1ee5c."}, {"id": "4ff07afe-e0b9-4fe3-9c03-48080b9b9da6", "metric": "service", "outcome": 1, "reason": "Xin x\\u00e1c nh\\u1eadn \\u0111\\u1ecba ch\\u1ec9 v\\u00e0 \\u0111\\u01b0a l\\u1ef1a ch\\u1ecdn \\u0111\\u1ed5i sang \\u0111\\u1ecba ch\\u1ec9 kh\\u00e1c."}, {"id": "83fab257-25b4-4ae4-8247-2f3fece9d828", "metric": "service", "outcome": 1, "reason": "C\\u00f3 \\u0111\\u1ec1 xu\\u1ea5t trong ng\\u1eef c\\u1ea3nh v\\u00e0 h\\u1ecfi ti\\u1ebfp game kh\\u00e1ch th\\u01b0\\u1eddng ch\\u01a1i."}, {"id": "e706532e-4d14-48ae-9641-9b9f1cfe8d8e", "metric": "service", "outcome": 1, "reason": "\\u0110\\u00e1p l\\u1eddi ch\\u00e0o l\\u1ecbch s\\u1ef1 v\\u00e0 g\\u1ee3i m\\u1edf c\\u00e1c nhu c\\u1ea7u c\\u1eeda h\\u00e0ng c\\u00f3 th\\u1ec3 h\\u1ed7 tr\\u1ee3."}, {"id": "2143d171-21f5-43e0-807d-8171695efcf8", "metric": "service", "outcome": 1, "reason": "\\u0110\\u00e1p l\\u1eddi ch\\u00e0o l\\u1ecbch s\\u1ef1 v\\u00e0 h\\u1ecfi nhu c\\u1ea7u \\u0111\\u1ec3 ti\\u1ebfp t\\u1ee5c."}]')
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
