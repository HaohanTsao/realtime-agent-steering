# Real-time Agent Steering System (Technical Demo)

**Important Note:**  This project is a technical research demonstration. It is designed to provide a reference example of how to simply implement a "Real-time Steering" mechanism for agents, inspired by the underlying technology of **Claude Code**. The design prioritizes the clear exhibition of core concepts and is not intended as a production-ready application.

## Project Goal

The primary goal of this project is to explore and demonstrate the real-time nature of Human-to-Agent (h2A) collaboration. Through a simplified architecture, we aim to help developers and researchers quickly understand:

  * How to receive and integrate human instructions in real-time into an ongoing agent workflow.
  * How to use `LangGraph` to construct a state machine that is interruptible, reversible, and can be replanned.
  * How to leverage WebSockets for bidirectional communication between the frontend and backend to achieve real-time interaction.

## Features

  * **Real-time Interaction:** Users can send guidance to the agent while it is running, and the agent will adjust its plan accordingly.
  * **Stateful Agent Workflow:** The agent's workflow is built as a state machine using LangGraph, with nodes for planning, researching, executing, and reporting.
  * **Interruptible and Replannable:** The agent's tasks can be interrupted by user guidance, triggering a replanning process to incorporate the new instructions.
  * **WebSocket Communication:** The frontend and backend communicate in real-time using WebSockets.

## Technology Stack

### Backend

  * **FastAPI:** For the web server and API endpoints.
  * **WebSockets:** For real-time, bidirectional communication.
  * **LangGraph:** To build the agent's stateful, multi-step workflow.

### Installation

1.  **Clone the repository:**
    ```sh
    git clone https://github.com/HaohanTsao/realtime-agent-steering.git
    cd realtime-agent-steering
    ```
2.  **Set up the backend:**
    ```sh
    cd backend
    python -m venv venv
    source venv/bin/activate  # On Windows, use `venv\Scripts\activate`
    pip install -r requirements.txt
    ```

### Running the Application

1.  **Start the backend server:**
    ```sh
    cd backend
    python app.py
    ```
2.  **Open the frontend:**
    ```sh
    cd frontend
    python -m http.server 8080
    ```
    Visit [http://localhost:8080/](http://localhost:8080/)