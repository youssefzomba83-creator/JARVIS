const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('jarvis', {
  backendUrl: process.env.JARVIS_BACKEND_URL || 'http://127.0.0.1:8765',
  token: process.env.JARVIS_AUTH_TOKEN || undefined,
  platform: process.platform,
  minimize: () => ipcRenderer.send('window:minimize'),
  maximize: () => ipcRenderer.send('window:maximize'),
  close: () => ipcRenderer.send('window:close'),
  setAlwaysOnTop: (value) => ipcRenderer.send('window:always-on-top', Boolean(value)),
  openExternal: (url) => ipcRenderer.invoke('external:open', url),
});
