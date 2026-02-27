"""
Notification API endpoints.
Real-time notifications for failures, anomalies, and alerts.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from sqlalchemy import select, and_, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.models import Notification
from app.schemas.schemas import NotificationResponse
from app.services.notifications import manager

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("/", response_model=list[NotificationResponse])
async def list_notifications(
    is_read: Optional[bool] = None,
    notification_type: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """List notifications with filters."""
    query = select(Notification)
    
    filters = []
    if is_read is not None:
        filters.append(Notification.is_read == is_read)
    if notification_type:
        filters.append(Notification.notification_type == notification_type)
    
    if filters:
        query = query.where(and_(*filters))
    
    query = query.order_by(Notification.sent_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.patch("/{notification_id}/read")
async def mark_read(notification_id: UUID, db: AsyncSession = Depends(get_db)):
    """Mark a notification as read."""
    from datetime import datetime, timezone
    
    result = await db.execute(
        select(Notification).where(Notification.id == notification_id)
    )
    notification = result.scalar_one_or_none()
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    notification.is_read = True
    notification.read_at = datetime.now(timezone.utc)
    await db.flush()
    return {"message": "Notification marked as read"}


@router.patch("/read-all")
async def mark_all_read(db: AsyncSession = Depends(get_db)):
    """Mark all notifications as read."""
    from datetime import datetime, timezone
    
    await db.execute(
        update(Notification)
        .where(Notification.is_read == False)
        .values(is_read=True, read_at=datetime.now(timezone.utc))
    )
    return {"message": "All notifications marked as read"}


@router.get("/unread-count")
async def unread_count(db: AsyncSession = Depends(get_db)):
    """Get count of unread notifications."""
    from sqlalchemy import func
    result = await db.execute(
        select(func.count(Notification.id)).where(Notification.is_read == False)
    )
    count = result.scalar()
    return {"unread_count": count}


# WebSocket for real-time notifications
@router.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    """WebSocket endpoint for real-time notification delivery."""
    await manager.connect(websocket, user_id)
    try:
        while True:
            # Keep connection alive, process incoming messages
            data = await websocket.receive_text()
            # Echo back for ping/pong
            await websocket.send_json({"type": "pong", "data": data})
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)
