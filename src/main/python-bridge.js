const { spawn } = require('child_process');
const path = require('path');
const { ipcMain } = require('electron');

class PythonBridge {
  constructor(mainWindow) {
    this.mainWindow = mainWindow;
    this.pythonProcess = null;
    this.isConnected = false;
  }

  start() {
    const pythonPath = path.join(__dirname, '../../venv/Scripts/python.exe'); // Windows
    // const pythonPath = path.join(__dirname, '../../venv/bin/python'); // Unix

    this.pythonProcess = spawn(pythonPath, [path.join(__dirname, '../agent/main.py')], {
      stdio: ['pipe', 'pipe', 'pipe'],
      cwd: path.join(__dirname, '../..')
    });

    this.pythonProcess.stdout.on('data', (data) => {
      const message = data.toString().trim();
      if (message) {
        this.handlePythonMessage(message);
      }
    });

    this.pythonProcess.stderr.on('data', (data) => {
      console.error(`Python stderr: ${data}`);
    });

    this.pythonProcess.on('close', (code) => {
      console.log(`Python process exited with code ${code}`);
      this.isConnected = false;
    });

    this.pythonProcess.on('error', (error) => {
      console.error(`Failed to start Python process: ${error}`);
      this.isConnected = false;
    });

    this.isConnected = true;
  }

  stop() {
    if (this.pythonProcess) {
      this.pythonProcess.kill();
      this.pythonProcess = null;
      this.isConnected = false;
    }
  }

  sendMessage(message) {
    if (this.pythonProcess && this.isConnected) {
      this.pythonProcess.stdin.write(message + '\n');
    }
  }

  handlePythonMessage(message) {
    // Parse message from Python
    // Expected format: TYPE:DATA
    const [type, ...dataParts] = message.split(':');
    const data = dataParts.join(':');

    // Send to renderer
    this.mainWindow.webContents.send('python-message', `${type}:${data}`);
  }

  // Specific command methods
  startVoice() {
    this.sendMessage('START_VOICE');
  }

  stopVoice() {
    this.sendMessage('STOP_VOICE');
  }

  sendUserMessage(message) {
    this.sendMessage(`MESSAGE:${message}`);
  }

  updateSettings(settings) {
    this.sendMessage(`SETTINGS:${JSON.stringify(settings)}`);
  }
}

module.exports = PythonBridge;
