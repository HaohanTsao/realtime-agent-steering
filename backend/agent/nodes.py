from typing import Dict, Any
from core.stream_processor import StreamProcessor

class AgentNodes:
    """
    Agent nodes - rule-based implementation
    """
    
    def __init__(self, processor: StreamProcessor):
        self.processor = processor
    
    async def planning_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Planning Node - Process query and guidance"""
        
        state["should_replan"] = False
        state["current_node"] = "planning"
        
        # Process with interruption checks
        state = await self.processor.process_node(
            "Planning",
            state,
            check_interval=3.0
        )
        
        # If no interruption, complete planning
        if not state.get("should_replan"):
            user_guidance = state.get("user_guidance", [])
            
            # Integrate guidance into processing
            if user_guidance:
                # Process latest guidance
                history_msg = f"📋 Planning: Processing query with {len(user_guidance)} guidance items"
                # Clear processed guidance to avoid reprocessing
                state["user_guidance"] = []
            else:
                history_msg = f"📋 Planning: Processing initial query"
            
            state["history"].append(history_msg)
        
        return state
    
    async def researching_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Research Node - Gather information"""
        
        state["current_node"] = "researching"
        
        # Process with interruption checks
        state = await self.processor.process_node(
            "Researching",
            state,
            check_interval=3.0
        )
        
        if not state.get("should_replan"):
            # Simulate research completion
            query = state.get("query", "")
            
            # Add simple research result to history
            if "performance" in query.lower():
                state["history"].append("🔍 Research: Found performance optimization strategies")
            elif "security" in query.lower():
                state["history"].append("🔍 Research: Identified security best practices")
            else:
                state["history"].append("🔍 Research: Gathered relevant information")
            
            state["history"].append("✅ Research phase completed")
        
        return state
    
    async def executing_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execution Node - Implement solution"""
        
        state["current_node"] = "executing"
        
        # Process with interruption checks
        state = await self.processor.process_node(
            "Executing",
            state,
            check_interval=3.0
        )
        
        if not state.get("should_replan"):
            # Simulate execution completion
            query = state.get("query", "")
            
            # Add execution results to history
            state["history"].append("⚙️ Execution: Started implementation")
            
            if "optimize" in query.lower():
                state["history"].append("⚙️ Execution: Applied optimization techniques")
            elif "enhance" in query.lower() or "improve" in query.lower():
                state["history"].append("⚙️ Execution: Implemented enhancements")
            
            state["history"].append("✅ Execution phase completed")
        
        return state
    
    async def report_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Generate Final Report"""
        
        state["current_node"] = "generating_report"
        
        # Process with interruption checks
        state = await self.processor.process_node(
            "Generating Report",
            state,
            check_interval=3.0
        )
        
        if not state.get("should_replan"):
            # Generate simplified report
            query = state.get("query", "")
            guidance_count = len(state.get("user_guidance", []))
            iteration_count = state.get("iteration_count", 0)
            
            report = {
                "summary": f"Successfully processed query: '{query[:50]}...'",
                "guidance_received": guidance_count,
                "replanning_iterations": iteration_count,
                "status": "SUCCESS"
            }
            
            # Add execution summary
            if iteration_count > 0:
                report["note"] = f"Adapted to {guidance_count} user guidance inputs through {iteration_count} replanning cycles"
            
            state["report"] = report
            state["history"].append("📊 Report generation completed")
        
        return state