from datetime import date, datetime
from zoneinfo import ZoneInfo

from app.config import settings


def tax_calendar_today() -> date:
    return datetime.now(ZoneInfo(settings.TIMEZONE)).date()
