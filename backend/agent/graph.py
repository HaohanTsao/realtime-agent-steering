from typing import TypedDict, List, Dict, Any, Literal
from langgraph.graph import StateGraph, END
from agent.nodes import AgentNodes
from core.stream_processor import StreamProcessor

class AgentState(TypedDict):
    """Simplified Agent State"""
    query: str
    user_guidance: List[str]
    should_replan: bool
    current_node: str
    history: List[str]
    report: Dict[str, Any]
    iteration_count: int

class RealtimeGraph:
    """
    Real-time collaboration graph structure
    """
    
    def __init__(self):
        self.processor = StreamProcessor()
        self.nodes = AgentNodes(self.processor)
        self.graph = None
        self._build_graph()
    
    def _build_graph(self):
        """Build simplified LangGraph workflow"""
        workflow = StateGraph(AgentState)
        
        # Register nodes (simplified to 4 main nodes)
        workflow.add_node("planning", self.nodes.planning_node)
        workflow.add_node("researching", self.nodes.researching_node)
        workflow.add_node("executing", self.nodes.executing_node)
        workflow.add_node("generating_report", self.nodes.report_node)
        
        # Set entry point
        workflow.set_entry_point("planning")
        
        # Planning -> Research or replan
        workflow.add_conditional_edges(
            "planning",
            self._check_replan_condition,
            {
                "replan": "planning",
                "continue": "researching"
            }
        )
        
        # Research -> Execute or replan
        workflow.add_conditional_edges(
            "researching",
            self._check_replan_condition,
            {
                "replan": "planning",
                "continue": "executing"
            }
        )
        
        # Execute -> Report or replan
        workflow.add_conditional_edges(
            "executing",
            self._check_replan_condition,
            {
                "replan": "planning",
                "continue": "generating_report"
            }
        )
        
        # Report -> End or replan
        workflow.add_conditional_edges(
            "generating_report",
            self._check_final_condition,
            {
                "replan": "planning",
                "end": END
            }
        )
        
        # Compile graph
        self.graph = workflow.compile()
    
    def _check_replan_condition(self, state: AgentState) -> Literal["replan", "continue"]:
        """Check if replanning is needed"""
        if state.get("should_replan", False):
            current_node = state.get("current_node", "unknown")
            guidance = state.get("user_guidance", [])
            
            if guidance:
                latest_guidance = guidance[-1]
                replan_msg = f"🔄 Received guidance '{latest_guidance}' in {current_node}, replanning..."
                
                if replan_msg not in state.get("history", []):
                    state["history"].append(replan_msg)
                    state["iteration_count"] = state.get("iteration_count", 0) + 1
            
            return "replan"
        
        return "continue"
    
    def _check_final_condition(self, state: AgentState) -> Literal["replan", "end"]:
        """Final check after report generation"""
        if state.get("should_replan", False):
            state["report"] = {}
            
            if "Report phase received new requirements, replanning..." not in state.get("history", []):
                state["history"].append("🔄 Report phase received new requirements, replanning...")
                state["iteration_count"] = state.get("iteration_count", 0) + 1
            
            return "replan"
        
        return "end"
    
    async def execute(self, 
                     initial_query: str, 
                     status_callback=None) -> Dict[str, Any]:
        """
        Execute graph workflow

        Args:
            initial_query: Initial query
            status_callback: Status callback function

        Returns:
            Final state dictionary
        """
        # Set status callback
        if status_callback:
            self.processor.status_callback = status_callback
        
        # Initialize simplified state
        initial_state = {
            "query": initial_query,
            "user_guidance": [],
            "should_replan": False,
            "current_node": "planning",
            "history": [f"🚀 Starting to process query: {initial_query}"],
            "report": {},
            "iteration_count": 0
        }
        
        try:
            # Execute graph
            final_state = await self.graph.ainvoke(initial_state)
            
            # Add completion summary
            final_state["history"].append(
                f"✨ Completed! Went through {final_state.get('iteration_count', 0)} replanning iterations"
            )
            
            return final_state
            
        except Exception as e:
            # Error handling
            error_state = initial_state.copy()
            error_state["history"].append(f"❌ Execution error: {str(e)}")
            error_state["report"] = {"status": "ERROR", "error": str(e)}
            return error_state
    
    def get_graph_visualization(self):
        """Get simplified graph visualization"""
        return """
        Planning → Researching → Executing → Report → END
            ↑←←←←←←←←←←←←←←←←←←←←←←←←←←←←↓
            (Any node can return to Planning on user guidance)
        """