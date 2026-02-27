"""
WebSocket manager for real-time notifications.
"""

import asyncio
import json
import logging
from typing import Dict, Set

import redis.asyncio as aioredis
from fastapi import WebSocket

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class ConnectionManager:
    """Manages WebSocket connections and Redis PubSub for real-time notifications."""
    
    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        self._redis = None
        self._pubsub = None
    
    async def connect(self, websocket: WebSocket, user_id: str = "anonymous"):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        self.active_connections[user_id].add(websocket)
        logger.info(f"WebSocket connected: {user_id}")
    
    def disconnect(self, websocket: WebSocket, user_id: str = "anonymous"):
        if user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
        logger.info(f"WebSocket disconnected: {user_id}")
    
    async def send_personal(self, message: dict, user_id: str):
        if user_id in self.active_connections:
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_json(message)
                except Exception:
                    self.disconnect(connection, user_id)
    
    async def broadcast(self, message: dict):
        disconnected = []
        for user_id, connections in self.active_connections.items():
            for connection in connections:
                try:
                    await connection.send_json(message)
                except Exception:
                    disconnected.append((connection, user_id))
        for connection, user_id in disconnected:
            self.disconnect(connection, user_id)
    
    async def start_redis_listener(self):
        """Subscribe to Redis PubSub and forward notifications to WebSocket clients."""
        try:
            self._redis = aioredis.from_url(settings.redis_url)
            self._pubsub = self._redis.pubsub()
            await self._pubsub.subscribe("notifications")
            
            logger.info("Redis PubSub listener started for notifications channel")
            
            async for message in self._pubsub.listen():
                if message["type"] == "message":
                    try:
                        data = json.loads(message["data"])
                        await self.broadcast(data)
                    except (json.JSONDecodeError, Exception) as e:
                        logger.error(f"Error processing Redis message: {e}")
        except Exception as e:
            logger.error(f"Redis PubSub error: {e}")
    
    async def stop_redis_listener(self):
        if self._pubsub:
            await self._pubsub.unsubscribe("notifications")
        if self._redis:
            await self._redis.close()


# Singleton
manager = ConnectionManager()
