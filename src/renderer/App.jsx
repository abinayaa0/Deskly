import React, { useState, useEffect, useRef } from 'react';
import './styles.css';

const { ipcRenderer } = window.require('electron');

function App() {
  const [transcription, setTranscription] = useState('');
  const [response, setResponse] = useState('');
  const [isVisible, setIsVisible] = useState(true);

  const [isProcessing, setIsProcessing] = useState(false);
  const [inputMessage, setInputMessage] = useState('');
  // Chat state
  const [messages, setMessages] = useState([
    { role: 'assistant', content: 'Hello! I am Deskly. How can I help you today?', id: 'init' }
  ]);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isProcessing]);

  useEffect(() => {
    // Listen for messages from main process
    ipcRenderer.on('python-message', (event, message) => {
      handlePythonMessage(message);
    });

    return () => {
      ipcRenderer.removeAllListeners('python-message');
    };
  }, []);

  const handlePythonMessage = (message) => {
    const firstColonIndex = message.indexOf(':');
    const type = message.substring(0, firstColonIndex);
    const data = message.substring(firstColonIndex + 1);

    switch (type) {
      case 'RESPONSE':
        // Decode newlines
        const decodedResponse = data.replace(/\\n/g, '\n');
        setIsProcessing(false);
        setMessages(prev => [...prev, { role: 'assistant', content: decodedResponse, id: Date.now() }]);
        break;
      default:
        console.log('Unknown message type:', type);
    }
  };

  const handleSendMessage = (e) => {
    e.preventDefault();
    if (inputMessage.trim()) {
      // Add user message to history immediately
      setMessages(prev => [...prev, { role: 'user', content: inputMessage, id: Date.now() }]);
      setIsProcessing(true);

      ipcRenderer.send('send-message', inputMessage);
      setInputMessage('');
    }
  };

  const minimize = () => {
    ipcRenderer.send('minimize-window');
  };

  const maximize = () => {
    ipcRenderer.send('maximize-window');
  };

  const close = () => {
    ipcRenderer.send('close-window'); // Or app.quit via main process if preferred
  };

  const openSettings = () => {
    // Toggle settings panel
    const settingsPanel = document.querySelector('.settings-panel');
    settingsPanel.classList.toggle('visible');
  };

  return (
    <div className={`app ${isVisible ? '' : 'hidden'}`}>
      <div className="header">
        <div className="title">Deskly (Agent Mode)</div>
        <div className="controls">
          <button onClick={openSettings} className="settings-btn">⚙️</button>
          <button onClick={minimize} className="minimize-btn">−</button>
          <button onClick={maximize} className="maximize-btn">☐</button>
          <button onClick={close} className="close-btn">×</button>
        </div>
      </div>

      <div className="main-content chat-layout">
        <div className="chat-history">
          {messages.map((msg) => (
            <div key={msg.id} className={`message-row ${msg.role === 'user' ? 'user-row' : 'agent-row'}`}>
              <div className={`message-bubble ${msg.role}`}>
                {msg.content}
              </div>
            </div>
          ))}

          {/* Thinking Indicator inside chat flow */}
          {isProcessing && (
            <div className="message-row agent-row">
              <div className="message-bubble assistant processing-bubble">
                <span className="dot">.</span><span className="dot">.</span><span className="dot">.</span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Status Bar removed as voice is gone */}


        <form className="chat-input-container" onSubmit={handleSendMessage}>
          <input
            type="text"
            className="chat-input"
            placeholder="Type a message..."
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
          />
          <button type="submit" className="send-btn">Send</button>
        </form>

        {/* 
        <div className="action-buttons">
          <button
            onClick={toggleVoice}
            className={`voice-btn ${isListening ? 'active' : ''}`}
          >
            {isListening ? 'Stop Listening' : 'Start Listening'}
          </button>
        </div> 
        */}
      </div>

      <div className="settings-panel">
        <h3>Settings</h3>
        <p style={{ padding: '0 1rem', fontSize: '0.9rem', color: '#ccc' }}>
          Settings for Deskly are currently managed via config files in future updates.
        </p>
        <button onClick={openSettings} className="close-settings">Close</button>
      </div>
    </div>
  );
}

export default App;
