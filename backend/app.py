from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from contextlib import asynccontextmanager
import asyncio
from typing import Dict, Set
from datetime import datetime

class ConnectionManager:
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()
        self.agent_task = None
        self.current_loop = None
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)
        
        await websocket.send_json({
            "type": "connection_established",
            "message": "Connection successful",
            "timestamp": datetime.now().isoformat()
        })
    
    def disconnect(self, websocket: WebSocket):
        self.active_connections.discard(websocket)
    
    async def broadcast(self, message: Dict):
        disconnected = set()
        
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.add(connection)
        
        for conn in disconnected:
            self.active_connections.discard(conn)

# Create connection manager instance
manager = ConnectionManager()

# Lifespan context manager
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup event
    print("🚀 Realtime Agent Steering System started")
    print("📡 WebSocket: ws://localhost:8000/ws")
    print("🌐 REST API: http://localhost:8000/api/")
    
    yield
    
    # Shutdown event
    if manager.agent_task:
        manager.agent_task.cancel()
    
    if manager.current_loop:
        await manager.current_loop.stop()
    
    print("👋 System shutdown")

# Create FastAPI application
app = FastAPI(
    title="Realtime Agent Steering API",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create connection manager instance
manager = ConnectionManager()

# Status callback function (for agent to push status to frontend)
async def status_callback(status: Dict):
    """Agent status update callback"""
    if status.get("type") == "execution_completed":
        await manager.broadcast({
            "type": "execution_completed",
            "data": status,
            "timestamp": datetime.now().isoformat()
        })
    else:
        await manager.broadcast({
            "type": "agent_status",
            "data": status,
            "timestamp": datetime.now().isoformat()
        })

@app.get("/")
async def root():
    """Root path - return simple welcome page"""
    return HTMLResponse(content="""
    <html>
        <head>
            <title>Realtime Agent Steering</title>
        </head>
        <body>
            <h1>Realtime Agent Steering System</h1>
            <p>WebSocket Endpoint: ws://localhost:8000/ws</p>
            <p>Status: Running</p>
        </body>
    </html>
    """)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint - Real-time bidirectional communication

    Message format:
    {
        "action": "start" | "guidance" | "stop" | "status",
        "data": {...}
    }
    """
    await manager.connect(websocket)
    
    try:
        while True:
            # Receive messages from frontend
            data = await websocket.receive_json()
            action = data.get("action")
            
            if action == "start":
                # Start new Agent execution
                query = data.get("data", {}).get("query", "Default query")
                
                if manager.agent_task and not manager.agent_task.done():
                    await websocket.send_json({
                        "type": "error",
                        "message": "Agent is currently running, please stop first"
                    })
                    continue

                # Start Agent
                await websocket.send_json({
                    "type": "agent_starting",
                    "message": f"Starting to process query: {query}"
                })
                
                # Create new agent loop instance
                from core.agent_loop import AgentLoop
                manager.current_loop = AgentLoop()
                
                # Start execution
                manager.agent_task = asyncio.create_task(
                    manager.current_loop.start(query, status_callback)
                )
                
            elif action == "guidance":
                # Add user guidance
                guidance = data.get("data", {}).get("message", "")
                
                if not guidance:
                    await websocket.send_json({
                        "type": "error",
                        "message": "Guidance message cannot be empty"
                    })
                    continue
                
                if not manager.current_loop:
                    await websocket.send_json({
                        "type": "error",
                        "message": "No Agent currently running"
                    })
                    continue
                
                # Add guidance to message queue
                await manager.current_loop.add_user_guidance(guidance)
                
                await websocket.send_json({
                    "type": "guidance_added",
                    "message": f"Guidance added: {guidance}",
                    "timestamp": datetime.now().isoformat()
                })
                
            elif action == "stop":
                # Stop Agent execution
                if manager.current_loop:
                    await manager.current_loop.stop()
                    
                if manager.agent_task:
                    manager.agent_task.cancel()
                    manager.agent_task = None
                
                manager.current_loop = None
                
                await websocket.send_json({
                    "type": "agent_stopped",
                    "message": "Agent execution stopped"
                })
                
            elif action == "status":
                # Get current status
                if manager.current_loop:
                    current_state = manager.current_loop.get_current_state()
                    await websocket.send_json({
                        "type": "current_status",
                        "data": current_state
                    })
                else:
                    await websocket.send_json({
                        "type": "current_status",
                        "data": {
                            "is_running": False,
                            "message": "Agent not running"
                        }
                    })
            
            elif action == "ping":
                # Heartbeat detection
                await websocket.send_json({
                    "type": "pong",
                    "timestamp": datetime.now().isoformat()
                })
            
            else:
                await websocket.send_json({
                    "type": "error",
                    "message": f"Unknown action: {action}"
                })
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print(f"Client disconnected")
    except Exception as e:
        print(f"WebSocket error: {e}")
        manager.disconnect(websocket)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)