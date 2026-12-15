from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.models.system_log import SystemLog, LogLevel, LogType


class LogService:
    """Service for logging system events to database - All messages in Vietnamese
    
    NOTE: This service does NOT commit. The caller is responsible for committing.
    Logging is non-blocking - errors are silently ignored to not affect main flow.
    """
    
    def __init__(self, db: AsyncSession, organization_id: UUID):
        self.db = db
        self.organization_id = organization_id
    
    async def _log(
        self,
        log_type: str,
        level: str,
        message: str,
        extra_data: Optional[dict] = None
    ) -> Optional[SystemLog]:
        """Internal method to create a log entry (non-blocking)"""
        try:
            log = SystemLog(
                organization_id=self.organization_id,
                log_type=log_type,
                level=level,
                message=message,
                extra_data=extra_data
            )
            self.db.add(log)
            # Do NOT commit here - let the caller handle transaction
            return log
        except Exception as e:
            # Log to console but don't raise - logging should never break main flow
            print(f"[LogService] Warning: Failed to log: {e}")
            return None
    
    # Convenience methods
    async def info(self, log_type: str, message: str, extra_data: Optional[dict] = None) -> Optional[SystemLog]:
        return await self._log(log_type, LogLevel.INFO.value, message, extra_data)
    
    async def success(self, log_type: str, message: str, extra_data: Optional[dict] = None) -> Optional[SystemLog]:
        return await self._log(log_type, LogLevel.SUCCESS.value, message, extra_data)
    
    async def warning(self, log_type: str, message: str, extra_data: Optional[dict] = None) -> Optional[SystemLog]:
        return await self._log(log_type, LogLevel.WARNING.value, message, extra_data)
    
    async def error(self, log_type: str, message: str, extra_data: Optional[dict] = None) -> Optional[SystemLog]:
        return await self._log(log_type, LogLevel.ERROR.value, message, extra_data)
    
    # API Key specific logs (Vietnamese)
    async def api_key_error(self, api_key_name: str, error_msg: str, api_key_id: Optional[str] = None) -> Optional[SystemLog]:
        """Log API key failure"""
        return await self.error(
            LogType.API_KEY.value,
            f"API key '{api_key_name}' gặp lỗi: {error_msg}",
            {"api_key_id": api_key_id, "error": error_msg}
        )
    
    async def api_key_fallback(self, from_key: str, to_key: str) -> Optional[SystemLog]:
        """Log API key fallback"""
        return await self.warning(
            LogType.API_KEY.value,
            f"Chuyển từ '{from_key}' sang '{to_key}' do lỗi. Key lỗi đã được đẩy xuống cuối danh sách.",
            {"from_key": from_key, "to_key": to_key}
        )
    
    async def api_key_promoted(self, key_name: str, position: int = 1) -> Optional[SystemLog]:
        """Log API key promotion to primary"""
        return await self.success(
            LogType.API_KEY.value,
            f"API key '{key_name}' được đưa lên vị trí {position}",
            {"key_name": key_name, "position": position}
        )
    
    async def api_key_reordered(self, key_type: str, new_order: list) -> Optional[SystemLog]:
        """Log API key reordering"""
        return await self.info(
            LogType.API_KEY.value,
            f"Đã sắp xếp lại thứ tự API keys ({key_type})",
            {"key_type": key_type, "new_order": new_order}
        )


def get_log_service(db: AsyncSession, organization_id: UUID) -> LogService:
    """Factory function to create LogService instance"""
    return LogService(db, organization_id)

