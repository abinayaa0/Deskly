const { app, BrowserWindow, Tray, Menu, globalShortcut, ipcMain } = require('electron');
const path = require('path');
const { spawn } = require('child_process');

let mainWindow;
let tray;
let pythonProcess;

function createWindow() {
  console.log("Electron: Creating UI window...");
  // Create overlay window
  mainWindow = new BrowserWindow({
    width: 400,
    height: 600, // Increased height for chat
    frame: false,
    alwaysOnTop: true,
    transparent: true,
    resizable: true, // Allow resizing during debug
    show: false,
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false,
      // preload: path.join(__dirname, 'preload.js') // Commented out as requested
    },
  });

  // Load the React app
  // In development, load from vite server if available (not implemented here yet), otherwise build
  // Since we run "npm run build:renderer" before start, we use the build output.
  const rendererPath = path.join(__dirname, '../../dist/renderer/index.html');
  console.log(`Electron: Loading UI from ${rendererPath}`);

  mainWindow.loadURL(`file://${rendererPath}`);

  // Position in bottom right corner
  const { screen } = require('electron');
  const primaryDisplay = screen.getPrimaryDisplay();
  const { width, height } = primaryDisplay.workAreaSize;
  mainWindow.setPosition(width - 420, height - 640);

  // Show window when ready to avoid flickering
  mainWindow.once('ready-to-show', () => {
    console.log("Electron: Window ready to show");
    mainWindow.show();
    mainWindow.focus();
  });

  // Open DevTools in development
  if (process.env.NODE_ENV === 'development' || true) { // Force devtools for debugging
    mainWindow.webContents.openDevTools({ mode: 'detach' });
  }

  console.log("Electron: UI window created");
}

function createTray() {
  const iconPath = path.join(__dirname, '../../assets/icon.png');
  try {
    tray = new Tray(iconPath);
  } catch (error) {
    console.error('Failed to create tray icon:', error);
    // Continue without tray icon if file doesn't exist
  }

  const contextMenu = Menu.buildFromTemplate([
    {
      label: 'Show ARIA',
      click: () => {
        mainWindow.show();
        mainWindow.focus();
      }
    },
    {
      label: 'Hide ARIA',
      click: () => mainWindow.hide()
    },
    { type: 'separator' },
    {
      label: 'Quit',
      click: () => {
        app.quit();
      }
    }
  ]);

  if (tray) {
    tray.setToolTip('ARIA - AI Assistant');
    tray.setContextMenu(contextMenu);

    // Click tray icon to toggle window
    tray.on('click', () => {
      if (mainWindow.isVisible()) {
        mainWindow.hide();
      } else {
        mainWindow.show();
        mainWindow.focus();
      }
    });
  }
}

function registerShortcuts() {
  // Register global shortcut (Ctrl+Space)
  globalShortcut.register('CommandOrControl+Space', () => {
    if (mainWindow.isVisible()) {
      mainWindow.hide();
    } else {
      mainWindow.show();
      mainWindow.focus();
    }
  });
}

function startPythonProcess() {
  // Start Python agent process
  const pythonExecutable = path.join(__dirname, '../../venv/Scripts/python.exe'); // Windows logic
  // const pythonPath = path.join(__dirname, '../../venv/bin/python'); // Unix (commented)

  const scriptPath = path.join(__dirname, '../agent/main.py');

  const pythonEnv = {
    ...process.env,
    PYTHONIOENCODING: 'utf-8',
    PYTHONLEGACYWINDOWSSTDIO: 'utf-8' // Helps with Windows encoding issues
  };

  console.log(`Electron: Spawning Python from ${pythonExecutable}`);

  pythonProcess = spawn(pythonExecutable, [scriptPath], {
    env: pythonEnv,
    stdio: ['pipe', 'pipe', 'pipe'],
    cwd: path.join(__dirname, '../..')
  });

  let pythonBuffer = '';

  pythonProcess.stdout.on('data', (data) => {
    pythonBuffer += data.toString();

    // Split by newline
    let lines = pythonBuffer.split('\n');

    // The last element is either an empty string (if data ended with \n)
    // or an incomplete line. We remove it and keep it in the buffer for next time.
    pythonBuffer = lines.pop();

    lines.forEach(line => {
      const message = line.trim();
      if (message) {
        console.log(`Python: ${message}`);

        // Forward specific messages to renderer
        if (mainWindow && !mainWindow.isDestroyed()) {
          if (message.startsWith('TRANSCRIPTION:') ||
            message.startsWith('RESPONSE:') ||
            message.startsWith('STATE:') ||
            message.startsWith('WAKE:') ||
            message.startsWith('ERROR:')) {
            mainWindow.webContents.send('python-message', message);
          }
        }
      }
    });
  });

  pythonProcess.stderr.on('data', (data) => {
    console.error(`Python Error: ${data}`);
  });

  pythonProcess.on('close', (code) => {
    console.log(`Python process exited with code ${code}`);
  });
}

function setupIPC() {
  ipcMain.on('send-message', (event, message) => {
    if (pythonProcess) {
      pythonProcess.stdin.write(`MESSAGE:${message}\n`);
    }
  });

  // Window controls
  ipcMain.on('minimize-window', () => {
    if (mainWindow) {
      mainWindow.minimize();
    }
  });

  ipcMain.on('close-window', () => {
    // Just hide to tray, don't quit
    if (mainWindow) {
      mainWindow.hide();
    }
  });

  ipcMain.on('maximize-window', () => {
    if (mainWindow) {
      if (mainWindow.isMaximized()) {
        mainWindow.unmaximize();
      } else {
        mainWindow.maximize();
      }
    }
  });

  // Handle messages from Python process (Legacy, unused if parsing stdout directly)
  ipcMain.on('python-message', (event, message) => {
    mainWindow.webContents.send('python-message', message);
  });
}

app.whenReady().then(() => {
  createWindow();
  createTray();
  registerShortcuts();
  startPythonProcess();
  setupIPC();

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow();
    }
  });
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

app.on('before-quit', () => {
  // Clean up
  if (pythonProcess) {
    pythonProcess.kill();
  }
  globalShortcut.unregisterAll();
});

// Auto-launch on startup (optional)
app.setLoginItemSettings({
  openAtLogin: true,
  openAsHidden: true
});
