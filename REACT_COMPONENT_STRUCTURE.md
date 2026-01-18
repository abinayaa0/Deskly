# ARIA React Component Structure

## Overview
ARIA uses a **single-page application (SPA)** architecture with one main component (`App`) that handles all UI functionality. The app is built with React 18 and uses functional components with hooks.

---

## Component Hierarchy

```
App (Main Component)
├── Header
│   ├── Title ("ARIA")
│   └── Controls
│       ├── Settings Button
│       ├── Minimize Button
│       └── Close Button
│
├── Chat Container (Primary UI)
│   ├── Chat History (Scrollable)
│   │   ├── Welcome Message (when empty)
│   │   ├── Message List (mapped)
│   │   │   ├── User Messages
│   │   │   ├── Assistant Messages
│   │   │   └── System/Error Messages
│   │   └── Thinking Indicator (conditional)
│   │
│   └── Chat Input Container
│       ├── Text Input Field
│       └── Send Button
│
├── Voice Controls (Hidden by default)
│   ├── Status Indicator
│   ├── Waveform Visualization
│   └── Voice Toggle Button
│
└── Settings Panel (Overlay)
    ├── Wake Word Input
    ├── Voice Selection Dropdown
    └── Close Button
```

---

## Component Breakdown

### 1. **App Component** (Main Container)
**File**: `src/renderer/App.jsx`

**Type**: Functional Component (Function Component)

**State Management**:
```javascript
// Chat State
const [messages, setMessages] = useState([])           // Chat message history
const [inputText, setInputText] = useState('')          // Current input text
const [isThinking, setIsThinking] = useState(false)    // Agent processing indicator

// Voice State (for future use)
const [isListening, setIsListening] = useState(false)   // Voice listening state
const [isSpeaking, setIsSpeaking] = useState(false)      // TTS speaking state
const [isVisible, setIsVisible] = useState(true)       // Window visibility

// Settings State
const [settings, setSettings] = useState({
  voice: 'en_US-lessac-medium',
  wakeWord: 'hey aria'
})
```

**Refs**:
```javascript
const waveformRef = useRef(null)        // Waveform DOM element
const animationRef = useRef(null)       // Animation interval ID
const chatHistoryRef = useRef(null)     // Chat history scroll container
const inputRef = useRef(null)           // Input field DOM element
```

**Key Functions**:
- `addMessage(role, content, type)` - Add message to chat history
- `handlePythonMessage(message)` - Process IPC messages from Python
- `sendMessage(messageText)` - Send user message to agent
- `handleKeyPress(e)` - Handle Enter key to send
- `updateState(state)` - Update voice pipeline state
- `toggleVoice()` - Enable/disable voice mode
- `minimize()` - Hide window
- `close()` - Close window
- `openSettings()` - Toggle settings panel

**Effects**:
- `useEffect` - IPC listener setup and cleanup
- `useEffect` - Auto-scroll chat history
- `useEffect` - Waveform animation control

---

### 2. **Header Component** (Inline)
**Location**: Inside `App` component

**Structure**:
```jsx
<div className="header">
  <div className="title">ARIA</div>
  <div className="controls">
    <button onClick={openSettings}>⚙️</button>
    <button onClick={minimize}>−</button>
    <button onClick={close}>×</button>
  </div>
</div>
```

**Purpose**: Window title and control buttons

---

### 3. **Chat Container** (Primary UI)
**Location**: Inside `App` component

#### 3.1 Chat History Panel
```jsx
<div className="chat-history" ref={chatHistoryRef}>
  {/* Welcome Message (conditional) */}
  {messages.length === 0 && (
    <div className="chat-welcome">
      <div className="welcome-icon">🤖</div>
      <div className="welcome-text">Hello! I'm ARIA...</div>
    </div>
  )}
  
  {/* Message List */}
  {messages.map((msg) => (
    <div className={`chat-message ${msg.role}`}>
      <div className="message-role">...</div>
      <div className={`message-content ${msg.type}`}>...</div>
    </div>
  ))}
  
  {/* Thinking Indicator (conditional) */}
  {isThinking && (
    <div className="chat-message assistant thinking">
      <span className="thinking-indicator">...</span>
      Thinking...
    </div>
  )}
</div>
```

**Message Types**:
- `user` - User messages (right-aligned, blue gradient)
- `assistant` - ARIA responses (left-aligned, glassmorphic)
- `system` - System/error messages (centered, red accent)

**Message Content Types**:
- `text` - Regular text message
- `voice` - Voice transcription
- `error` - Error message
- `tool` - Tool execution result

#### 3.2 Chat Input Container
```jsx
<div className="chat-input-container">
  <input
    ref={inputRef}
    type="text"
    className="chat-input"
    value={inputText}
    onChange={(e) => setInputText(e.target.value)}
    onKeyPress={handleKeyPress}
    disabled={isThinking}
  />
  <button
    className="send-button"
    onClick={() => sendMessage(inputText)}
    disabled={!inputText.trim() || isThinking}
  >
    Send
  </button>
</div>
```

---

### 4. **Voice Controls** (Hidden)
**Location**: Inside `App` component
**Status**: Currently hidden (`display: 'none'`)

**Structure**:
```jsx
<div className="voice-controls" style={{ display: 'none' }}>
  <div className="status-indicator">...</div>
  <div className="waveform-container">...</div>
  <button onClick={toggleVoice}>...</button>
</div>
```

**Purpose**: Reserved for future voice mode activation

---

### 5. **Settings Panel** (Overlay)
**Location**: Inside `App` component
**Visibility**: Toggled via `openSettings()` function

**Structure**:
```jsx
<div className="settings-panel">
  <h3>Settings</h3>
  <div className="setting-item">
    <label>Wake Word:</label>
    <input value={settings.wakeWord} onChange={...} />
  </div>
  <div className="setting-item">
    <label>Voice:</label>
    <select value={settings.voice} onChange={...}>...</select>
  </div>
  <button onClick={openSettings}>Close</button>
</div>
```

---

## Data Flow

### Message Flow
```
User Input
    ↓
sendMessage()
    ↓
addMessage('user', text) → messages state updated
    ↓
ipcRenderer.send('send-message', text)
    ↓
Python Agent processes
    ↓
IPC: 'RESPONSE:...' received
    ↓
handlePythonMessage()
    ↓
addMessage('assistant', response) → messages state updated
    ↓
UI re-renders with new message
```

### State Updates
```
Python Message → handlePythonMessage() → State Update
    ↓
'RESPONSE:' → setIsThinking(false) + addMessage()
'ERROR:' → setIsThinking(false) + addMessage('system')
'STATE:listening' → setIsListening(true)
'STATE:speaking' → setIsSpeaking(true)
```

---

## Component Props

**App Component**: No props (receives data via IPC)

**Child Components**: All inline, no props passed (state managed in App)

---

## Hooks Usage

### useState Hooks
- `messages` - Chat history array
- `inputText` - Input field value
- `isThinking` - Processing indicator
- `isListening` - Voice listening state
- `isSpeaking` - TTS speaking state
- `isVisible` - Window visibility
- `settings` - User settings object

### useEffect Hooks
1. **IPC Listener Setup**:
   ```javascript
   useEffect(() => {
     ipcRenderer.on('python-message', handlePythonMessage);
     inputRef.current?.focus();
     return () => ipcRenderer.removeAllListeners('python-message');
   }, []);
   ```

2. **Auto-scroll Chat**:
   ```javascript
   useEffect(() => {
     chatHistoryRef.current.scrollTop = chatHistoryRef.current.scrollHeight;
   }, [messages]);
   ```

3. **Waveform Animation**:
   ```javascript
   useEffect(() => {
     if (isListening) startWaveformAnimation();
     else stopWaveformAnimation();
     return () => stopWaveformAnimation();
   }, [isListening]);
   ```

### useRef Hooks
- `waveformRef` - Waveform DOM element
- `animationRef` - Animation interval ID
- `chatHistoryRef` - Chat scroll container
- `inputRef` - Input field element

---

## Event Handlers

### User Interactions
- `onClick` - Button clicks (send, settings, minimize, close)
- `onChange` - Input field changes
- `onKeyPress` - Enter key to send message

### IPC Events
- `ipcRenderer.on('python-message')` - Receive messages from Python

### IPC Sends
- `ipcRenderer.send('send-message', text)` - Send text to agent
- `ipcRenderer.send('start-voice')` - Enable voice mode
- `ipcRenderer.send('stop-voice')` - Disable voice mode

---

## Styling

**CSS File**: `src/renderer/styles.css`

**Key CSS Classes**:
- `.app` - Main container
- `.header` - Top bar
- `.chat-container` - Chat wrapper
- `.chat-history` - Scrollable message area
- `.chat-message` - Individual message
- `.chat-input-container` - Input wrapper
- `.chat-input` - Text input field
- `.send-button` - Send button
- `.thinking-indicator` - Animated dots
- `.settings-panel` - Settings overlay

---

## Component Architecture Pattern

**Pattern**: **Single Component Architecture** (Monolithic)

**Rationale**:
- Simple, single-page chat interface
- All state managed in one place
- Easy to understand and maintain
- No need for complex component hierarchy yet

**Future Refactoring Opportunities**:
- Extract `ChatHistory` component
- Extract `ChatInput` component
- Extract `Message` component
- Extract `SettingsPanel` component
- Create `Header` component
- Add context for state management (if needed)

---

## File Structure

```
src/renderer/
├── App.jsx          # Main App component (349 lines)
├── main.jsx         # React entry point
├── index.html       # HTML template
└── styles.css       # All styles
```

---

## Dependencies

**React Imports**:
```javascript
import React, { useState, useEffect, useRef } from 'react';
```

**Electron IPC**:
```javascript
const { ipcRenderer } = window.require('electron');
```

**CSS**:
```javascript
import './styles.css';
```

---

## Component Lifecycle

1. **Mount**:
   - Component renders
   - IPC listener attached
   - Input field focused
   - Welcome message shown (if no messages)

2. **Update**:
   - State changes trigger re-render
   - Chat auto-scrolls to bottom
   - Thinking indicator shows/hides

3. **Unmount**:
   - IPC listeners removed
   - Animation intervals cleared

---

## Current Component Status

✅ **Implemented**:
- Chat interface (history + input)
- Message display (user/assistant/system)
- Thinking indicator
- Enter key to send
- Auto-scroll
- Settings panel
- Window controls

🔧 **Ready for Future**:
- Voice controls (code present, hidden)
- Tool result display (framework ready)
- Message timestamps (data stored, not displayed)
- Keyboard shortcuts (can be added)

---

## Summary

**Component Type**: Functional Component with Hooks
**Architecture**: Single Component (Monolithic)
**State Management**: React useState hooks
**Communication**: Electron IPC
**Styling**: CSS classes with glassmorphism theme
**Pattern**: Presentational + Container (combined)

The component structure is simple and focused, perfect for a chat interface. All functionality is contained in the `App` component, making it easy to understand and modify.

