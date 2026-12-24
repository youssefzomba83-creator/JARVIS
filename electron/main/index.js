const { app, BrowserWindow, dialog, shell } = require('electron');
const path = require('node:path');
const { BackendService } = require('../services/backend');

const isDev = Boolean(process.env.JARVIS_DEV || process.defaultApp);
const backend = new BackendService();
let mainWindow = null;
let shuttingDown = false;

if (!app.requestSingleInstanceLock()) {
  app.quit();
}

async function createWindow() {
  const backendUrl = await backend.start();
  process.env.JARVIS_BACKEND_URL = backendUrl;
  process.env.JARVIS_AUTH_TOKEN = backend.token;
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 900,
    minWidth: 1100,
    minHeight: 650,
    frame: false,
    title: 'J.A.R.V.I.S.',
    backgroundColor: '#030B16',
    autoHideMenuBar: true,
    webPreferences: {
      preload: path.join(__dirname, '../preload/index.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });
  mainWindow.on('closed', () => { mainWindow = null; });
  if (isDev) {
    await mainWindow.loadURL('http://127.0.0.1:5173');
  } else {
    await mainWindow.loadFile(path.join(__dirname, '../../frontend/dist/index.html'));
  }
}

app.whenReady().then(() => {
  ipcMainHandlers();
  createWindow().catch((error) => {
    console.error(error.message);
    dialog.showErrorBox('J.A.R.V.I.S. backend unavailable', error.message);
    if (mainWindow) mainWindow.destroy();
    app.quit();
  });
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
}).catch((error) => {
  console.error(error.message);
  app.quit();
});

function ipcMainHandlers() {
  const { ipcMain } = require('electron');
  ipcMain.on('window:minimize', () => mainWindow?.minimize());
  ipcMain.on('window:maximize', () => {
    if (!mainWindow) return;
    if (mainWindow.isMaximized()) mainWindow.unmaximize();
    else mainWindow.maximize();
  });
  ipcMain.on('window:close', () => mainWindow?.close());
  ipcMain.on('window:always-on-top', (_event, value) => mainWindow?.setAlwaysOnTop(Boolean(value)));
  ipcMain.handle('external:open', async (_event, url) => {
    if (typeof url !== 'string' || !url.startsWith('https://')) return false;
    await shell.openExternal(url);
    return true;
  });
}

app.on('second-instance', () => {
  if (mainWindow) {
    if (mainWindow.isMinimized()) mainWindow.restore();
    mainWindow.focus();
  }
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});

app.on('before-quit', async (event) => {
  if (shuttingDown) return;
  event.preventDefault();
  shuttingDown = true;
  await backend.stop();
  app.quit();
});
