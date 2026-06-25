/**
 * Phoenix AI — Electron Main Process
 * Creates the desktop app window and manages the backend server lifecycle.
 */
const { app, BrowserWindow, shell, ipcMain, Menu, Tray, nativeImage } = require('electron')
const { spawn } = require('child_process')
const path = require('path')
const http = require('http')

const BACKEND_PORT = 8000
const FRONTEND_PORT = 5173
const isDev = process.env.NODE_ENV === 'development' || !app.isPackaged

let mainWindow = null
let backendProcess = null
let tray = null

// ── Backend lifecycle ─────────────────────────────────────────────────

function startBackend() {
  if (backendProcess) return

  const backendDir = isDev
    ? path.join(__dirname, '..', 'backend')
    : path.join(process.resourcesPath, 'backend')

  const pythonBin = isDev
    ? 'python'
    : path.join(process.resourcesPath, 'venv', 'bin', 'python')

  console.log('[Phoenix] Starting backend at', backendDir)

  backendProcess = spawn(
    pythonBin,
    ['-m', 'uvicorn', 'app.main:app', '--port', String(BACKEND_PORT), '--host', '127.0.0.1'],
    {
      cwd: backendDir,
      env: { ...process.env, PYTHONUNBUFFERED: '1' },
    }
  )

  backendProcess.stdout.on('data', (d) => {
    const line = d.toString().trim()
    if (line) console.log('[Backend]', line)
  })
  backendProcess.stderr.on('data', (d) => {
    const line = d.toString().trim()
    if (line) console.warn('[Backend]', line)
  })
  backendProcess.on('exit', (code) => {
    console.log('[Phoenix] Backend exited with code', code)
    backendProcess = null
  })
}

function stopBackend() {
  if (backendProcess) {
    backendProcess.kill()
    backendProcess = null
  }
}

function waitForBackend(maxWaitMs = 15000) {
  return new Promise((resolve, reject) => {
    const start = Date.now()
    const check = () => {
      const req = http.get(`http://localhost:${BACKEND_PORT}/health`, (res) => {
        if (res.statusCode === 200) {
          resolve(true)
        } else {
          retry()
        }
      })
      req.on('error', retry)
      req.setTimeout(500, () => { req.destroy(); retry() })
    }
    const retry = () => {
      if (Date.now() - start > maxWaitMs) {
        reject(new Error('Backend did not start in time'))
      } else {
        setTimeout(check, 500)
      }
    }
    check()
  })
}

// ── Window creation ───────────────────────────────────────────────────

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1400,
    height: 900,
    minWidth: 900,
    minHeight: 600,
    title: 'Phoenix AI',
    backgroundColor: '#0D0D0F',
    titleBarStyle: process.platform === 'darwin' ? 'hiddenInset' : 'default',
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
    },
    icon: path.join(__dirname, 'assets', 'icon.png'),
    show: false,   // show after content loads
  })

  // Load the app
  if (isDev) {
    mainWindow.loadURL(`http://localhost:${FRONTEND_PORT}`)
    mainWindow.webContents.openDevTools()
  } else {
    mainWindow.loadFile(path.join(__dirname, '..', 'frontend', 'dist', 'index.html'))
  }

  mainWindow.once('ready-to-show', () => {
    mainWindow.show()
    mainWindow.focus()
  })

  // Open external links in system browser
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    shell.openExternal(url)
    return { action: 'deny' }
  })

  mainWindow.on('closed', () => {
    mainWindow = null
  })
}

function createTray() {
  try {
    const iconPath = path.join(__dirname, 'assets', 'tray-icon.png')
    const icon = nativeImage.createFromPath(iconPath)
    tray = new Tray(icon.isEmpty() ? nativeImage.createEmpty() : icon)
    tray.setToolTip('Phoenix AI')
    const menu = Menu.buildFromTemplate([
      { label: 'Open Phoenix', click: () => mainWindow?.show() },
      { type: 'separator' },
      { label: 'Quit', click: () => app.quit() },
    ])
    tray.setContextMenu(menu)
    tray.on('click', () => {
      if (mainWindow) {
        mainWindow.isVisible() ? mainWindow.hide() : mainWindow.show()
      }
    })
  } catch (e) {
    console.warn('[Phoenix] Tray creation failed (non-fatal):', e)
  }
}

function createAppMenu() {
  const template = [
    ...(process.platform === 'darwin' ? [{
      label: 'Phoenix',
      submenu: [
        { role: 'about' },
        { type: 'separator' },
        { role: 'services' },
        { type: 'separator' },
        { role: 'hide' },
        { role: 'hideOthers' },
        { role: 'unhide' },
        { type: 'separator' },
        { role: 'quit' },
      ],
    }] : []),
    {
      label: 'Edit',
      submenu: [
        { role: 'undo' }, { role: 'redo' }, { type: 'separator' },
        { role: 'cut' }, { role: 'copy' }, { role: 'paste' },
        { role: 'selectAll' },
      ],
    },
    {
      label: 'View',
      submenu: [
        { role: 'reload' },
        { role: 'forceReload' },
        { role: 'toggleDevTools' },
        { type: 'separator' },
        { role: 'resetZoom' }, { role: 'zoomIn' }, { role: 'zoomOut' },
        { type: 'separator' },
        { role: 'togglefullscreen' },
      ],
    },
    {
      label: 'Window',
      submenu: [
        { role: 'minimize' }, { role: 'zoom' },
        ...(process.platform === 'darwin' ? [
          { type: 'separator' }, { role: 'front' },
        ] : [{ role: 'close' }]),
      ],
    },
  ]
  Menu.setApplicationMenu(Menu.buildFromTemplate(template))
}

// ── IPC handlers ──────────────────────────────────────────────────────

ipcMain.handle('get-version', () => app.getVersion())
ipcMain.handle('get-backend-url', () => `http://localhost:${BACKEND_PORT}`)
ipcMain.handle('open-external', (_, url) => shell.openExternal(url))

// ── App lifecycle ─────────────────────────────────────────────────────

app.whenReady().then(async () => {
  createAppMenu()

  if (!isDev) {
    // Production: start the Python backend, wait for it
    startBackend()
    try {
      await waitForBackend(20000)
      console.log('[Phoenix] Backend ready ✓')
    } catch (e) {
      console.error('[Phoenix] Backend failed to start:', e)
    }
  }

  createWindow()
  createTray()
})

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit()
  }
})

app.on('activate', () => {
  if (BrowserWindow.getAllWindows().length === 0) {
    createWindow()
  }
})

app.on('before-quit', () => {
  stopBackend()
})

// Security: prevent new window creation
app.on('web-contents-created', (_, contents) => {
  contents.on('will-navigate', (event, url) => {
    const parsedUrl = new URL(url)
    const allowedOrigins = [
      `http://localhost:${FRONTEND_PORT}`,
      `http://localhost:${BACKEND_PORT}`,
      'app://',
    ]
    if (!allowedOrigins.some((o) => url.startsWith(o))) {
      event.preventDefault()
      shell.openExternal(url)
    }
  })
})
