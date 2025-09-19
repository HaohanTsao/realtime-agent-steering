class RealtimeAgentClient {
    constructor() {
        this.ws = null;
        this.isConnected = false;
        this.isRunning = false;
        
        // DOM Elements
        this.elements = {
            // Connection
            statusDot: document.getElementById('statusDot'),
            statusText: document.getElementById('statusText'),
            
            // Chat Interface
            messageInput: document.getElementById('messageInput'),
            sendBtn: document.getElementById('sendBtn'),
            stopBtn: document.getElementById('stopBtn'),
            messagesArea: document.getElementById('messagesArea'),
            
            // Status
            currentNode: document.getElementById('currentNode'),
            spinner: document.getElementById('spinner'),
            
            // Workflow
            workflowNodes: document.querySelectorAll('.workflow-node')
        };
        
        this.init();
    }
    
    init() {
        this.connectWebSocket();
        this.bindEvents();
    }
    
    connectWebSocket() {
        const wsUrl = `ws://${window.location.hostname}:8000/ws`;
        
        try {
            this.ws = new WebSocket(wsUrl);
            
            this.ws.onopen = () => {
                this.isConnected = true;
                this.updateConnectionStatus(true);
                this.addSystemMessage('Connected to server');
            };
            
            this.ws.onmessage = (event) => {
                const message = JSON.parse(event.data);
                this.handleMessage(message);
            };
            
            this.ws.onclose = () => {
                this.isConnected = false;
                this.updateConnectionStatus(false);
                this.addSystemMessage('Disconnected from server');
                
                // Retry connection
                setTimeout(() => {
                    this.connectWebSocket();
                }, 5000);
            };
            
            this.ws.onerror = (error) => {
                console.error('WebSocket error:', error);
            };
            
        } catch (error) {
            console.error('Unable to establish connection:', error);
        }
    }
    
    bindEvents() {
        // Send button
        this.elements.sendBtn.addEventListener('click', () => {
            this.sendMessage();
        });
        
        // Stop button
        this.elements.stopBtn.addEventListener('click', () => {
            this.stopExecution();
        });
        
        // Enter key to send
        this.elements.messageInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                this.sendMessage();
            }
        });
        
        // Heartbeat
        setInterval(() => {
            if (this.isConnected) {
                this.send({ action: 'ping' });
            }
        }, 30000);
    }
    
    sendMessage() {
        const message = this.elements.messageInput.value.trim();
        
        if (!message) return;
        
        if (!this.isConnected) {
            this.addSystemMessage('Not connected to server');
            return;
        }
        
        // Add user message to chat
        this.addUserMessage(message);
        
        if (!this.isRunning) {
            // Start execution with query
            this.send({
                action: 'start',
                data: { query: message }
            });
        } else {
            // Send guidance
            this.send({
                action: 'guidance',
                data: { message: message }
            });
        }
        
        // Clear input
        this.elements.messageInput.value = '';
    }
    
    stopExecution() {
        this.send({ action: 'stop' });
    }
    
    handleMessage(message) {
        const { type, data } = message;
        
        switch (type) {
            case 'connection_established':
                // Connection already handled in onopen
                break;
                
            case 'agent_starting':
                this.onAgentStart(message);
                break;
                
            case 'agent_status':
                this.updateAgentStatus(data);
                break;
                
            case 'execution_completed':
                this.onExecutionComplete(data);
                break;
                
            case 'agent_stopped':
                this.onExecutionStop();
                break;
                
            case 'guidance_added':
                this.addSystemMessage('Guidance received - replanning...');
                break;
                
            case 'error':
                this.addSystemMessage(`Error: ${message.message}`);
                break;
                
            default:
                console.log('Received:', message);
        }
    }
    
    onAgentStart(message) {
        this.isRunning = true;
        
        // Clear welcome message if exists
        const welcome = this.elements.messagesArea.querySelector('.welcome-message');
        if (welcome) {
            welcome.remove();
        }
        
        // Update UI
        this.elements.stopBtn.disabled = false;
        this.elements.spinner.style.display = 'inline-block';
        this.elements.currentNode.textContent = 'Starting...';
        this.elements.messageInput.placeholder = 'Type additional guidance...';
        
        this.clearNodeHighlights();
        this.addSystemMessage('Agent started');
    }
    
    onExecutionStop() {
        this.isRunning = false;
        
        // Update UI
        this.elements.stopBtn.disabled = true;
        this.elements.spinner.style.display = 'none';
        this.elements.currentNode.textContent = 'Ready';
        this.elements.messageInput.placeholder = 'Type your query or guidance...';
        
        this.clearNodeHighlights();
        this.addSystemMessage('Agent stopped');
    }
    
    onExecutionComplete(data) {
        this.isRunning = false;
        
        // Update UI
        this.elements.stopBtn.disabled = true;
        this.elements.spinner.style.display = 'none';
        this.elements.currentNode.textContent = 'Completed';
        this.elements.messageInput.placeholder = 'Type your query or guidance...';
        
        // Display report
        if (data.report) {
            this.displayReport(data.report);
        }
        
        this.addSystemMessage('Execution completed');
        
        // Reset after delay
        setTimeout(() => {
            this.elements.currentNode.textContent = 'Ready';
            this.clearNodeHighlights();
        }, 3000);
    }
    
    updateAgentStatus(status) {
        const { node, message } = status;
        
        // Update current node display
        if (node) {
            this.elements.currentNode.textContent = node;
            this.highlightNode(node);
        }
        
        // Add relevant messages
        if (message) {
            // Only show important status messages
            if (message.includes('Starting execution') ||
                message.includes('Completed') || 
                message.includes('guidance') ||
                message.includes('replan')) {
                this.addAgentMessage(message);
            }
        }
    }
    
    highlightNode(nodeName) {
        this.clearNodeHighlights();
        
        const nodeMap = {
            'Planning': 'planning',
            'Researching': 'researching',
            'Executing': 'executing',
            'Generating Report': 'generating_report'
        };
        
        const nodeId = nodeMap[nodeName];
        if (nodeId) {
            const nodeElement = document.querySelector(`[data-node="${nodeId}"]`);
            if (nodeElement) {
                nodeElement.classList.add('active');
                
                // Mark previous nodes as completed
                const allNodes = ['planning', 'researching', 'executing', 'generating_report'];
                const currentIndex = allNodes.indexOf(nodeId);
                
                for (let i = 0; i < currentIndex; i++) {
                    const prevNode = document.querySelector(`[data-node="${allNodes[i]}"]`);
                    if (prevNode) {
                        prevNode.classList.add('completed');
                    }
                }
            }
        }
    }
    
    clearNodeHighlights() {
        this.elements.workflowNodes.forEach(node => {
            node.classList.remove('active', 'completed');
        });
    }
    
    displayReport(report) {
        const reportHtml = `
            <div class="report-container">
                <h4>📊 Execution Report</h4>
                <p><strong>Summary:</strong> ${report.summary || 'Completed'}</p>
                <p><strong>Status:</strong> ${report.status || 'SUCCESS'}</p>
            </div>
        `;
        
        const message = document.createElement('div');
        message.className = 'message message-agent';
        message.innerHTML = `
            <div class="message-bubble">
                ${reportHtml}
            </div>
        `;
        
        this.elements.messagesArea.appendChild(message);
        this.scrollToBottom();
    }
    
    addUserMessage(text) {
        const message = document.createElement('div');
        message.className = 'message message-user';
        message.innerHTML = `
            <div class="message-bubble">${this.escapeHtml(text)}</div>
            <div class="message-time">${this.getTime()}</div>
        `;
        
        this.elements.messagesArea.appendChild(message);
        this.scrollToBottom();
    }
    
    addAgentMessage(text) {
        const message = document.createElement('div');
        message.className = 'message message-agent';
        message.innerHTML = `
            <div class="message-bubble">${this.escapeHtml(text)}</div>
            <div class="message-time">${this.getTime()}</div>
        `;
        
        this.elements.messagesArea.appendChild(message);
        this.scrollToBottom();
    }
    
    addSystemMessage(text) {
        const message = document.createElement('div');
        message.className = 'message-system';
        message.textContent = text;
        
        this.elements.messagesArea.appendChild(message);
        this.scrollToBottom();
    }
    
    scrollToBottom() {
        this.elements.messagesArea.scrollTop = this.elements.messagesArea.scrollHeight;
    }
    
    updateConnectionStatus(connected) {
        if (connected) {
            this.elements.statusDot.className = 'status-dot connected';
            this.elements.statusText.textContent = 'Connected';
        } else {
            this.elements.statusDot.className = 'status-dot disconnected';
            this.elements.statusText.textContent = 'Disconnected';
        }
    }
    
    send(data) {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            this.ws.send(JSON.stringify(data));
        }
    }
    
    getTime() {
        return new Date().toLocaleTimeString('en-US', { 
            hour: '2-digit', 
            minute: '2-digit' 
        });
    }
    
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// Start application
document.addEventListener('DOMContentLoaded', () => {
    const client = new RealtimeAgentClient();
});