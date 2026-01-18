# Deskly - Intelligent Desktop Agent



**Deskly** is a powerful, desktop-native AI assistant designed to bridge the gap between natural language and operating system control. Unlike standard chatbots, Deskly has **agentic capabilities**—it doesn't just talk; it *acts* on your local machine to file files, launch applications, and manage your digital workspace.

---

## Key Features
-  Gmail integration (read, search, reply via OAuth)
-  File system navigation and recent file discovery
-  System application control
-  Agentic reasoning with tool orchestration
-  Local-first execution (privacy focused)


## Agentic Reason+Act (ReAct) Architecture

Deskly is not a static chatbot; it is an agent that thinks and acts. It uses the **ReAct pattern** to iteratively solve problems:

1.  **Thought**: The LLM analyzes the user request and determines the next logical step.
2.  **Act**: The agent selects an appropriate tool from its registry (e.g., search files, read email).
3.  **Observe**: Use the tool's output to verify success or gather new data.
4.  **Reflect**: Decide if the goal is met or if further actions are required.

Deskly's intelligence is grounded in a suite of powerful tools:

| Tool | Capabilities |
| :--- | :--- |
| ** File System** | `list_files`, `read_file`, `recent_files` (Smart directory navigation) |
| ** Email** | `read_emails`, `send_email`, `search_emails` (Gmail OAuth API) |
| ** Browser** | `search_web`, `open_url` (Headless web interaction) |
| ** System** | `open_application`, `get_system_info` (Process & App management) |
| ** Weather** | `get_weather` (Real-time weather data using OpenWeatherMap API) |
| ** Welcome** | `get_welcome`, `get_status` (Agent status) |

---

## Technical Architecture

Deskly adopts a robust **multi-process architecture** to ensure stability and separation of concerns.

```mermaid
graph TD
    subgraph Frontend [Electron Renderer Process]
        UI[React UI] -- IPC Messages --> Main[Electron Main]
    end

    subgraph Backend [Python Agent Process]
        Main -- stdin/stdout --> Agent[Core Agent]
        Agent -- ReAct Loop --> Tools[Tool Registry]
        
        subgraph ToolSuite [Available Tools]
            Files[File Tool]
            Email[Email Tool]
            Browser[Browser Tool]
            System[System Tool]
            Weather[Weather Tool]
            Welcome[Welcome Tool]
        end
        
        Tools --> ToolSuite
        ToolSuite -- Action Output --> Agent
    end

    subgraph Intelligence
        Agent -- Inference --> LLM[Local LLM / Ollama]
        Agent -- RAG --> Memory[ChromaDB / SQLite]
    end
```

### Technology Stack
*   **Frontend**: React 18, Vite, Electron, CSS Modules.
*   **AI Orchestration**: LangChain, LangGraph.
*   **Model Inference**: Ollama (Llama 3.1), Python 3.10+.
*   **Memory**: ChromaDB (Vector Search), SQLite (History).
*   **System Integration**: `subprocess`, `psutil`, `pyautogui`.

---

##  React Component Hierarchy

Deskly uses a streamlined Single Component Architecture for its React frontend, designed for low-latency updates and simple state management.


```mermaid
graph TD
    App[App.jsx - Main Container]
    App --> Header[Header - Window Controls]
    App --> Chat[Chat Interface]
    App --> Settings[Settings Panel]

    Chat --> History[Message History Log]
    Chat --> Input[Input Field & Send]
    
    subgraph State Management
        State1[Messages State]
        State2[Thinking State]
        State3[Settings State]
    end
```

**Key Components:**
*   **App.jsx**: The monolithic container handling all IPC logic, state, and UI rendering.
*   **Header**: Custom window controls (Minimize, Close, Maximize) for the frameless Electron window.
*   **Chat History**: Renders user queries, agent responses, and tool outputs with specific styling.
*   **Settings Panel**: Overlay for configuring API keys or preferences.

---

##  Installation

### Prerequisites
*   Node.js (v16+)
*   Python (v3.10+)
*   [Ollama](https://ollama.com/) (running locally)

### Setup

1.  **Clone the repository**
    ```bash
    git clone https://github.com/yourusername/aria-assistant.git
    cd aria-assistant
    ```

2.  **Install Frontend Dependencies**
    ```bash
    npm install
    ```

3.  **Setup Backend Virtual Environment**
    ```bash
    # Windows
    python -m venv venv
    .\venv\Scripts\activate
    pip install -r requirements.txt
    ```

4.  **Configure Environment**
    Create a `.env` file in the root:
    ```env
    OLLAMA_MODEL=llama3.1:8b
    # Optional: EMAIL_USER, EMAIL_PASS for email features
    ```

5.  **Run the Application**
    ```bash
    npm start
    ```

---

##  Usage

Once launched, Deskly runs as a desktop overlay. You can interact with it via the chat interface to perform tasks like:


---

## Example Interactions

| Reading Emails | Opening Applications |
| :---: | :---: |
| ![Reading emails](screenshots/read-emails.png) | ![Opening apps](screenshots/open-apps.png) |

| Checking Weather | Browser Automation |
| :---: | :---: |
| ![Weather Check](screenshots/weather-info.png) | ![Maps Route](screenshots/browser-maps.png) |

---

## 📸 Example Interactions

| Reading Emails | Opening Applications |
| :---: | :---: |
| ![Reading emails](screenshots/read-emails.png) | ![Opening apps](screenshots/open-apps.png) |

| Checking Weather | Browser Automation |
| :---: | :---: |
| ![Weather Check](screenshots/weather-info.png) | ![Maps Route](screenshots/browser-maps.png) |

---

##  Author

Built by **[Abinaya]** 
