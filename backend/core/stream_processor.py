import asyncio
from typing import Dict, Any, Optional, Callable, List
from dataclasses import dataclass
from enum import Enum
from core.async_queue import message_queue, MessagePriority

class NodeStatus(Enum):
    """Node execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    INTERRUPTED = "interrupted"
    REPLANNING = "replanning"

@dataclass
class ProcessingState:
    """Processing state"""
    current_node: str
    status: NodeStatus
    progress: float
    messages: List[str]
    should_replan: bool = False
    user_guidance: List[str] = None
    
    def __post_init__(self):
        if self.user_guidance is None:
            self.user_guidance = []

class StreamProcessor:
    """
    Stream processor - Simulates Claude Code execution mechanism
    - Fine-grained checking within nodes
    - Supports interruption and replanning
    - Real-time status pushing
    """
    
    def __init__(self, status_callback: Optional[Callable] = None):
        self.status_callback = status_callback
        self.abort_signal = asyncio.Event()
        self.current_state = ProcessingState(
            current_node="idle",
            status=NodeStatus.PENDING,
            progress=0,
            messages=[]
        )
    
    async def process_node(self, 
                          node_name: str,
                          state: Dict[Any, Any],
                          check_interval: float = 2.0) -> Dict[Any, Any]:
        """
        Execute node and periodically check messages
        - Break long tasks into small steps
        - Check message queue after each step
        """
        self.current_state.current_node = node_name
        self.current_state.status = NodeStatus.RUNNING
        self.current_state.progress = 0
        
        await self._notify_status(f"Starting execution: {node_name}")
        
        # Simulate breaking task into multiple steps (like yield points)
        total_steps = 5  # Each node divided into 5 checkpoints
        
        for step in range(total_steps):
            # Check interrupt signal
            if self.abort_signal.is_set():
                self.current_state.status = NodeStatus.INTERRUPTED
                await self._notify_status(f"Node {node_name} interrupted")
                break
            
            # Execute a small portion of work
            progress = (step + 1) * 20
            self.current_state.progress = progress
            await self._notify_status(f"{node_name}: {progress}%")
            
            # Simulate work (would actually call part of node_func logic)
            await asyncio.sleep(check_interval)
            
            # Check message queue (key h2A mechanism)
            guidance = await self._check_for_guidance()
            if guidance:
                # Received user guidance
                self.current_state.user_guidance.append(guidance)
                self.current_state.should_replan = True
                self.current_state.status = NodeStatus.REPLANNING
                
                await self._notify_status(
                    f"💡 Received guidance: '{guidance}', preparing to replan..."
                )
                
                # Update state and return early
                state["user_guidance"] = self.current_state.user_guidance
                state["should_replan"] = True
                return state
        
        # Normal node completion
        self.current_state.status = NodeStatus.COMPLETED
        self.current_state.progress = 100
        await self._notify_status(f"✅ Completed: {node_name}")
        
        return state
    
    async def _check_for_guidance(self) -> Optional[str]:
        """Check if there are user guidance messages"""
        if message_queue.has_messages():
            message = await message_queue.dequeue(timeout=0.1)
            if message and message.priority == MessagePriority.USER_GUIDANCE:
                return message.content
        return None
    
    async def _notify_status(self, message: str):
        """Notify status changes"""
        self.current_state.messages.append(message)
        
        if self.status_callback:
            await self.status_callback({
                "node": self.current_state.current_node,
                "status": self.current_state.status.value,
                "progress": self.current_state.progress,
                "message": message,
                "should_replan": self.current_state.should_replan
            })
    
    def abort(self):
        """Trigger interrupt"""
        self.abort_signal.set()
    
    def reset(self):
        """Reset processor state"""
        self.abort_signal.clear()
        self.current_state = ProcessingState(
            current_node="idle",
            status=NodeStatus.PENDING,
            progress=0,
            messages=[]
        )

# Global processor instance (initialized later in app.py)
processor: Optional[StreamProcessor] = None