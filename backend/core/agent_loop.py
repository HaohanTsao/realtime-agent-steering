import asyncio
from typing import Optional, Callable, Dict, Any
from core.async_queue import message_queue, MessagePriority
from agent.graph import RealtimeGraph

class AgentLoop:
    """
    Agent execution loop coordinator
    Integrates message queue, graph execution and real-time monitoring
    """
    
    def __init__(self):
        self.graph = RealtimeGraph()
        self.is_running = False
        self.current_task = None
        self.status_callback = None
        self.execution_lock = asyncio.Lock()
    
    async def start(self, 
                   initial_query: str,
                   status_callback: Optional[Callable] = None):
        """
        Start Agent execution loop

        Args:
            initial_query: Initial query
            status_callback: Status update callback
        """
        self.is_running = True
        self.status_callback = status_callback
        
        # Execute two coroutines in parallel
        await asyncio.gather(
            self._execute_graph(initial_query),     # Main execution
            self._monitor_status(),                 # Status monitoring
            return_exceptions=True
        )
    
    async def _execute_graph(self, initial_query: str):
        """Execute LangGraph workflow"""
        async with self.execution_lock:
            try:
                # Notify execution start
                await self._notify_status({
                    "type": "execution_started",
                    "message": f"Starting to process: {initial_query}",
                    "query": initial_query
                })
                
                # Execute graph
                self.current_task = asyncio.create_task(
                    self.graph.execute(
                        initial_query,
                        status_callback=self.status_callback
                    )
                )
                
                # Wait for completion
                final_state = await self.current_task
                
                # Notify execution completion
                if self.status_callback:
                    await self.status_callback({
                        "type": "execution_completed",
                        "message": "Execution completed",
                        "report": final_state.get("report", {}),
                        "history": final_state.get("history", [])
                    })

                self.is_running = False
                
            except asyncio.CancelledError:
                if self.status_callback:
                    await self._notify_status({
                        "type": "execution_cancelled",
                        "message": "Execution cancelled"
                    })
            except Exception as e:
                if self.status_callback:
                    await self._notify_status({
                        "type": "execution_error",
                        "message": f"Execution error: {str(e)}",
                        "error": str(e)
                    })
                self.is_running = False
    
    async def _monitor_status(self):
        """Monitor execution status"""
        while self.is_running:
            try:
                await asyncio.sleep(5)  # Update every 5 seconds
                
                if self.graph.processor.current_state:
                    state = self.graph.processor.current_state
                    await self._notify_status({
                        "type": "progress_update",
                        "node": state.current_node,
                        "progress": state.progress,
                        "status": state.status.value
                    })
                    
            except Exception as e:
                print(f"Monitoring error: {e}")
    
    async def add_user_guidance(self, guidance: str):
        """Add user guidance message"""
        await message_queue.enqueue(
            guidance,
            priority=MessagePriority.USER_GUIDANCE
        )
        
        await self._notify_status({
            "type": "guidance_received",
            "message": f"Received guidance: {guidance}",
            "guidance": guidance
        })
    
    async def stop(self):
        """Stop execution loop"""
        self.is_running = False
        
        # Interrupt current task
        if self.current_task and not self.current_task.done():
            self.current_task.cancel()
            
        # Interrupt processor
        if self.graph.processor:
            self.graph.processor.abort()
        
        # Clear message queue
        await message_queue.clear()
        
        await self._notify_status({
            "type": "execution_stopped",
            "message": "Execution stopped"
        })
    
    async def _notify_status(self, status: Dict[str, Any]):
        """Notify status changes"""
        if self.status_callback:
            try:
                await self.status_callback(status)
            except Exception as e:
                print(f"Status notification error: {e}")
    
    def get_current_state(self) -> Dict[str, Any]:
        """Get current execution state"""
        if self.graph.processor.current_state:
            state = self.graph.processor.current_state
            return {
                "is_running": self.is_running,
                "current_node": state.current_node,
                "progress": state.progress,
                "status": state.status.value,
                "messages": state.messages[-5:]  # Last 5 messages
            }
        
        return {
            "is_running": self.is_running,
            "current_node": "idle",
            "progress": 0,
            "status": "pending",
            "messages": []
        }