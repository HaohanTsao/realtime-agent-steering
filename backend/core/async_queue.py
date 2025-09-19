import asyncio
from typing import Any, Optional, List
from dataclasses import dataclass
from enum import Enum

class MessagePriority(Enum):
    """Message priority"""
    USER_GUIDANCE = 1  # User guidance has highest priority
    SYSTEM = 2         # System messages
    NORMAL = 3         # Normal messages

@dataclass
class Message:
    """Message structure"""
    content: Any
    priority: MessagePriority = MessagePriority.NORMAL
    timestamp: float = 0

class AsyncMessageQueue:
    """
    Simulate Claude Code h2A asynchronous message queue
    - Non-blocking enqueue/dequeue
    - Promise-like callback mechanism
    - Priority processing
    """
    
    def __init__(self):
        self.messages: List[Message] = []
        self.waiters: List[asyncio.Future] = []
        self._lock = asyncio.Lock()
    
    async def enqueue(self, content: Any, priority: MessagePriority = MessagePriority.NORMAL):
        """Non-blocking enqueue"""
        async with self._lock:
            message = Message(content, priority, asyncio.get_event_loop().time())
            
            # Insert by priority
            inserted = False
            for i, msg in enumerate(self.messages):
                if message.priority.value < msg.priority.value:
                    self.messages.insert(i, message)
                    inserted = True
                    break
            
            if not inserted:
                self.messages.append(message)
            
            # Immediately notify waiters (non-blocking)
            if self.waiters:
                waiter = self.waiters.pop(0)
                if not waiter.done():
                    waiter.set_result(None)
    
    async def dequeue(self, timeout: Optional[float] = None) -> Optional[Message]:
        """Non-blocking dequeue"""
        async with self._lock:
            if self.messages:
                return self.messages.pop(0)
            
            # Create Future wait (like Promise)
            future = asyncio.Future()
            self.waiters.append(future)
        
        try:
            await asyncio.wait_for(future, timeout)
            async with self._lock:
                if self.messages:
                    return self.messages.pop(0)
        except asyncio.TimeoutError:
            async with self._lock:
                if future in self.waiters:
                    self.waiters.remove(future)
            return None
        
        return None
    
    def has_messages(self) -> bool:
        """Check if there are pending messages"""
        return len(self.messages) > 0
    
    def peek(self) -> Optional[Message]:
        """Look at but don't remove next message"""
        return self.messages[0] if self.messages else None
    
    async def clear(self):
        """Clear queue"""
        async with self._lock:
            self.messages.clear()
            # Cancel all waiters
            for waiter in self.waiters:
                if not waiter.done():
                    waiter.cancel()
            self.waiters.clear()

# Global message queue instance
message_queue = AsyncMessageQueue()