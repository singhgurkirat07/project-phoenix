/**
 * Phoenix AI — Electron Preload Script
 * Exposes a safe, typed API from the main process to the renderer.
 * All Node.js APIs are sandboxed — only these methods are accessible.
 */
const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('electronAPI', {
  // App info
  getVersion: () => ipcRenderer.invoke('get-version'),
  getBackendUrl: () => ipcRenderer.invoke('get-backend-url'),

  // Platform info
  platform: process.platform,    // 'darwin' | 'win32' | 'linux'
  isElectron: true,

  // Open URLs in system browser
  openExternal: (url) => ipcRenderer.invoke('open-external', url),
})
