# Deskly - Intelligent Desktop Agent

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![React](https://img.shields.io/badge/frontend-React%20%7C%20Electron-61DAFB)
![Python](https://img.shields.io/badge/backend-Python%20%7C%20LangChain-3776AB)
![AI](https://img.shields.io/badge/AI-Local%20LLM-orange)

**Deskly** is a powerful, desktop-native AI assistant designed to bridge the gap between natural language and operating system control. Unlike standard chatbots, Deskly has **agentic capabilities**—it doesn't just talk; it *acts* on your local machine to file files, launch applications, and manage your digital workspace.

---

## 🚀 Key Features

*   **💻 Native System Control**: capabilities to open applications, manage file systems, and execute safe commands directly on the host OS.
*   **🧠 Local & Private Intelligence**: Powered by local LLMs (Ollama/Llama 3) for private, offline-capable reasoning.
*   **🤖 Agentic Workflow**: Uses a **LangGraph** architecture (Planning → Action → Reflection) to break down complex user requests into executable steps.
*   **🖥️ Hybrid Architecture**: Combines the reactive, modern UI of **React/Electron** with the powerful data science ecosystem of **Python**.
*   **🔌 Extensible Tool Registry**: Modular tool system allowing easy addition of new capabilities (Email, Files, Browser, System).

---

## 🛠️ Technical Architecture

Deskly adopts a robust **multi-process architecture** to ensure stability and separation of concerns.

```mermaid
graph TD
    subgraph Frontend [Electron Renderer Process]
        UI[React UI] -- IPC Messages --> Main[Electron Main]
    end

    subgraph Backend [Python Agent Process]
        Main -- stdin/stdout --> Agent[Core Agent]
        Agent -- Tool Calls --> Tools[Tool Registry]
        Tools -- OS Access --> System[File System / OS]
    end

    subgraph Intelligence
        Agent -- Inference --> LLM[Local LLM / Ollama]
        Agent -- RAG --> Memory[ChromaDB Vector Store]
    end
```

### Technology Stack
*   **Frontend**: React 18, Vite, Electron, CSS Modules (Glassmorphism UI).
*   **AI Orchestration**: LangChain, LangGraph.
*   **Model Inference**: Ollama (Llama 3.1), Python 3.10+.
*   **Memory**: ChromaDB (Vector Search), SQLite (History).
*   **System Integration**: `subprocess`, `psutil`, `pyautogui`.

---

## 📁 React Component Hierarchy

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

## �📦 Installation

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

## 💡 Usage

Once launched, ARIA runs as a desktop overlay. You can interact with it via the chat interface to perform tasks like:

*   *"Find the most recent PDF in my downloads folder."*
*   *"Open Spotify and VS Code."*
*   *"Summarize the last email from my boss."*
*   *"Organize my desktop by moving screenshots to the Pictures folder."*

---

## 👨‍💻 Author

Built by **[Abinaya]** as a demonstration of modern Agentic AI engineering.
