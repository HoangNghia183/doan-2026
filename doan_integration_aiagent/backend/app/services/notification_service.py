"""WebSocket Notification Service - Real-time notifications for staff"""
from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, Set, List
import json
import asyncio
from datetime import datetime
import uuid
import sys


class ConnectionManager:
    """Manage WebSocket connections"""
    
    def __init__(self):
        # staff_id -> Set of WebSocket connections
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        # conversation_id -> Set of staff_ids watching
        self.conversation_watchers: Dict[str, Set[str]] = {}
    
    async def connect(self, websocket: WebSocket, staff_id: str):
        """Connect a staff member (websocket should already be accepted)"""
        # Note: websocket.accept() should be called before this method
        if staff_id not in self.active_connections:
            self.active_connections[staff_id] = set()
        
        self.active_connections[staff_id].add(websocket)
        print(f"Staff {staff_id} connected. Total connections: {len(self.active_connections[staff_id])}")
    
    def disconnect(self, websocket: WebSocket, staff_id: str):
        """Disconnect a staff member"""
        if staff_id in self.active_connections:
            self.active_connections[staff_id].discard(websocket)
            
            if not self.active_connections[staff_id]:
                del self.active_connections[staff_id]
        
        # Remove from all conversation watchers
        for conv_id in list(self.conversation_watchers.keys()):
            if staff_id in self.conversation_watchers[conv_id]:
                self.conversation_watchers[conv_id].discard(staff_id)
                if not self.conversation_watchers[conv_id]:
                    del self.conversation_watchers[conv_id]
    
    async def send_to_staff(self, staff_id: str, message: dict):
        """Send message to a specific staff member"""
        message_type = message.get("type", "unknown")
        conversation_id = message.get("conversation_id", "N/A")
        
        if staff_id not in self.active_connections:
            print(f"[NOTIFICATION] No active connections for staff {staff_id}. Message type: {message_type}, Conversation: {conversation_id}", flush=True)
            return
        
        connection_count = len(self.active_connections[staff_id])
        print(f"[NOTIFICATION] Sending {message_type} to staff {staff_id} (conversation: {conversation_id}). Active connections: {connection_count}", flush=True)
        
        disconnected = []
        sent_count = 0
        for connection in self.active_connections[staff_id]:
            try:
                await connection.send_json(message)
                sent_count += 1
            except WebSocketDisconnect:
                disconnected.append(connection)
            except Exception as e:
                print(f"[NOTIFICATION] Error sending {message_type} to staff {staff_id}: {e}", flush=True)
                disconnected.append(connection)
        
        print(f"[NOTIFICATION] Successfully sent {message_type} to {sent_count}/{connection_count} connections for staff {staff_id}", flush=True)
        
        # Clean up disconnected
        for conn in disconnected:
            self.active_connections[staff_id].discard(conn)
    
    async def broadcast_to_organization(self, organization_id: str, message: dict):
        """Broadcast message to all staff in an organization"""
        # In a real implementation, you'd query the database for all staff
        # For now, broadcast to all connected staff
        for staff_id in list(self.active_connections.keys()):
            await self.send_to_staff(staff_id, message)
    
    async def watch_conversation(self, conversation_id: str, staff_id: str):
        """Mark staff as watching a conversation"""
        if conversation_id not in self.conversation_watchers:
            self.conversation_watchers[conversation_id] = set()
        
        self.conversation_watchers[conversation_id].add(staff_id)
    
    async def unwatch_conversation(self, conversation_id: str, staff_id: str):
        """Unmark staff as watching a conversation"""
        if conversation_id in self.conversation_watchers:
            self.conversation_watchers[conversation_id].discard(staff_id)
    
    async def notify_conversation_update(self, conversation_id: str, message: dict):
        """Notify all watchers of a conversation"""
        if conversation_id not in self.conversation_watchers:
            return
        
        for staff_id in self.conversation_watchers[conversation_id]:
            await self.send_to_staff(staff_id, message)


# Singleton instance
connection_manager = ConnectionManager()


class SyncNotificationManager:
    """Manage WebSocket connections for product sync status notifications.

    Clients connect per-organization: /ws/sync-status/{org_id}
    Server pushes ``sync_completed`` and ``sync_failed`` events.
    """

    def __init__(self):
        # org_id (str) -> set of WebSocket connections
        self.active_connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, org_id: str):
        await websocket.accept()
        self.active_connections.setdefault(org_id, set()).add(websocket)

    def disconnect(self, websocket: WebSocket, org_id: str):
        if org_id in self.active_connections:
            self.active_connections[org_id].discard(websocket)
            if not self.active_connections[org_id]:
                del self.active_connections[org_id]

    async def broadcast_to_org(self, org_id: str, message: dict):
        if org_id not in self.active_connections:
            return
        dead: list[WebSocket] = []
        for ws in list(self.active_connections[org_id]):
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.active_connections[org_id].discard(ws)

    async def notify_sync_completed(
        self,
        org_id: str,
        stats: dict,
        triggered_by: str = "scheduled",
    ):
        await self.broadcast_to_org(org_id, {
            "type": "sync_completed",
            "org_id": org_id,
            "triggered_by": triggered_by,
            "created": stats.get("created", 0),
            "updated": stats.get("updated", 0),
            "errors": stats.get("errors", 0),
            "deactivated": stats.get("deactivated", 0),
            "timestamp": datetime.utcnow().isoformat(),
        })

    async def notify_sync_failed(self, org_id: str, error: str, consecutive: int):
        await self.broadcast_to_org(org_id, {
            "type": "sync_failed",
            "org_id": org_id,
            "error": error,
            "consecutive_failures": consecutive,
            "timestamp": datetime.utcnow().isoformat(),
        })

    async def notify_sync_progress(
        self,
        org_id: str,
        processed: int,
        total: int,
        job_id: str,
    ):
        await self.broadcast_to_org(org_id, {
            "type": "sync_progress",
            "org_id": org_id,
            "processed": processed,
            "total": total,
            "job_id": job_id,
            "timestamp": datetime.utcnow().isoformat(),
        })


# Singleton for sync notifications
sync_notification_manager = SyncNotificationManager()


class NotificationService:
    """Service to send notifications"""
    
    @staticmethod
    async def notify_new_conversation(
        staff_id: str,
        conversation_id: uuid.UUID,
        customer_name: str = None,
        preview: str = None,
    ):
        """Notify staff of new assigned conversation"""
        print(f"[NOTIFICATION] notify_new_conversation called: staff_id={staff_id}, conversation_id={conversation_id}, customer_name={customer_name}", flush=True)
        
        message = {
            "type": "conversation_assigned",
            "conversation_id": str(conversation_id),
            "customer_name": customer_name,
            "preview": preview,
            "timestamp": datetime.utcnow().isoformat(),
        }
        
        print(f"[NOTIFICATION] Broadcasting conversation_assigned event to staff {staff_id} for conversation {conversation_id}", flush=True)
        await connection_manager.send_to_staff(str(staff_id), message)
        print(f"[NOTIFICATION] conversation_assigned event sent to staff {staff_id}", flush=True)
    
    @staticmethod
    async def notify_admins_new_conversation(
        organization_id: uuid.UUID,
        conversation_id: uuid.UUID,
        assigned_staff_id: str = None,
        customer_name: str = None,
        preview: str = None,
        db = None,
    ):
        """Notify all admins in organization about new conversation assignment"""
        print(f"[NOTIFICATION] notify_admins_new_conversation called: organization_id={organization_id}, conversation_id={conversation_id}, assigned_staff_id={assigned_staff_id}", flush=True)
        
        if not db:
            print(f"[NOTIFICATION] No database session provided, skipping admin notification", flush=True)
            return
        
        # Query all active admin users in the organization
        from sqlalchemy import select
        from app.models import User
        from app.models.user import TENANT_ADMIN_ROLES
        
        result = await db.execute(
            select(User).where(
                User.organization_id == organization_id,
                User.role.in_(TENANT_ADMIN_ROLES),
                User.is_active == True,
            )
        )
        admins = result.scalars().all()
        
        print(f"[NOTIFICATION] Found {len(admins)} active admin(s) in organization {organization_id}", flush=True)
        
        message = {
            "type": "conversation_assigned",
            "conversation_id": str(conversation_id),
            "customer_name": customer_name,
            "preview": preview,
            "assigned_staff_id": assigned_staff_id,
            "timestamp": datetime.utcnow().isoformat(),
        }
        
        # Send notification to all admins
        notified_count = 0
        for admin in admins:
            admin_id = str(admin.id)
            print(f"[NOTIFICATION] Notifying admin {admin_id} ({admin.email}) about conversation {conversation_id}", flush=True)
            await connection_manager.send_to_staff(admin_id, message)
            notified_count += 1
        
        print(f"[NOTIFICATION] Notified {notified_count} admin(s) about conversation {conversation_id}", flush=True)
    
    @staticmethod
    async def notify_new_message(
        conversation_id: uuid.UUID,
        message_id: uuid.UUID,
        sender: str,
        content: str,
        staff_id: str = None,
        organization_id: uuid.UUID = None,
        db = None,
    ):
        """Notify about new message in conversation
        
        If staff_id is provided, notify that staff.
        Also notify all admins in the organization if organization_id and db are provided.
        """
        print(f"[NOTIFICATION] notify_new_message called: conversation_id={conversation_id}, message_id={message_id}, sender={sender}, staff_id={staff_id}", flush=True)
        
        message = {
            "type": "new_message",
            "conversation_id": str(conversation_id),
            "message_id": str(message_id),
            "id": str(message_id),  # alias cho client cũ dùng msg.id
            "sender": sender,
            "content": content[:100],  # Preview
            "timestamp": datetime.utcnow().isoformat(),
        }
        
        # Notify assigned staff if provided
        if staff_id:
            print(f"[NOTIFICATION] Notifying staff {staff_id} about new message", flush=True)
            await connection_manager.send_to_staff(str(staff_id), message)
            print(f"[NOTIFICATION] Notification sent to staff {staff_id}", flush=True)
        else:
            # Notify all watchers
            print(f"[NOTIFICATION] Notifying all conversation watchers about new message", flush=True)
            await connection_manager.notify_conversation_update(
                str(conversation_id),
                message
            )
        
        # Also notify all admins in the organization
        if organization_id and db:
            print(f"[NOTIFICATION] Notifying all admins in organization {organization_id} about new message", flush=True)
            # Query all active admin users in the organization
            from sqlalchemy import select
            from app.models import User
            from app.models.user import TENANT_ADMIN_ROLES
            
            result = await db.execute(
                select(User).where(
                    User.organization_id == organization_id,
                    User.role.in_(TENANT_ADMIN_ROLES),
                    User.is_active == True,
                )
            )
            admins = result.scalars().all()
            
            print(f"[NOTIFICATION] Found {len(admins)} active admin(s) to notify about new message", flush=True)
            
            # Send notification to all admins
            for admin in admins:
                admin_id = str(admin.id)
                # Skip if this admin is the one who sent the message (if staff_id matches)
                if staff_id and admin_id == staff_id:
                    continue
                print(f"[NOTIFICATION] Notifying admin {admin_id} ({admin.email}) about new message", flush=True)
                await connection_manager.send_to_staff(admin_id, message)
            
            print(f"[NOTIFICATION] Notified {len(admins)} admin(s) about new message", flush=True)
    
    @staticmethod
    async def notify_conversation_status_changed(
        organization_id: uuid.UUID,
        conversation_id: uuid.UUID,
        status: str,
        db,
        assigned_staff_id: uuid.UUID | None = None,
    ):
        """Push status change to admins (and assigned staff) so dashboard list stays in sync."""
        message = {
            "type": "conversation_status_changed",
            "conversation_id": str(conversation_id),
            "status": status,
            "timestamp": datetime.utcnow().isoformat(),
        }
        if assigned_staff_id:
            await connection_manager.send_to_staff(str(assigned_staff_id), message)
        from sqlalchemy import select
        from app.models import User
        from app.models.user import TENANT_ADMIN_ROLES

        result = await db.execute(
            select(User).where(
                User.organization_id == organization_id,
                User.role.in_(TENANT_ADMIN_ROLES),
                User.is_active == True,
            )
        )
        admins = result.scalars().all()
        for admin in admins:
            aid = str(admin.id)
            if assigned_staff_id and aid == str(assigned_staff_id):
                continue
            await connection_manager.send_to_staff(aid, message)
    
    @staticmethod
    async def notify_escalation(
        staff_id: str,
        conversation_id: uuid.UUID,
        reason: str = "Low confidence",
    ):
        """Notify staff of conversation escalation"""
        message = {
            "type": "escalation",
            "conversation_id": str(conversation_id),
            "reason": reason,
            "timestamp": datetime.utcnow().isoformat(),
        }
        await connection_manager.send_to_staff(str(staff_id), message)
    
    @staticmethod
    async def notify_conversation_resolved(
        staff_id: str,
        conversation_id: uuid.UUID,
    ):
        """Notify staff that conversation is resolved"""
        message = {
            "type": "conversation_resolved",
            "conversation_id": str(conversation_id),
            "timestamp": datetime.utcnow().isoformat(),
        }
        await connection_manager.send_to_staff(str(staff_id), message)
    
    @staticmethod
    async def notify_queue_update(
        organization_id: uuid.UUID,
        queue_size: int,
    ):
        """Broadcast queue size update to organization"""
        message = {
            "type": "queue_update",
            "queue_size": queue_size,
            "timestamp": datetime.utcnow().isoformat(),
        }
        await connection_manager.broadcast_to_organization(
            str(organization_id),
            message
        )
