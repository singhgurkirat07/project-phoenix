# Phoenix AI — Desktop App (Electron)

## Development

```bash
# Run frontend and backend first
make backend    # Terminal 1
make frontend   # Terminal 2

# Then launch Electron in dev mode (loads from localhost:5173)
cd project-phoenix
npm install  # installs electron + electron-builder
npm run electron:dev
```

## Building distributable installers

### Prerequisites
```bash
npm install
cd frontend && npm run build  # build React app first
```

### macOS (.dmg + .zip, arm64 + x64)
```bash
npm run electron:build:mac
# Output: dist-electron/Phoenix AI-1.0.0.dmg
```

### Windows (.exe NSIS installer)
```bash
npm run electron:build:win
# Output: dist-electron/Phoenix AI Setup 1.0.0.exe
```

### Linux (.AppImage + .deb)
```bash
npm run electron:build:linux
# Output: dist-electron/Phoenix AI-1.0.0.AppImage
```

## How it works

In **development**, Electron loads from `http://localhost:5173` and the
Python backend must already be running at port 8000.

In **production** (packaged app), Electron:
1. Spawns the Python backend (bundled in `resources/backend/`)
2. Waits up to 20s for it to be ready at port 8000
3. Loads the built frontend from `frontend/dist/index.html`
4. Sets up a system tray icon with show/hide and quit

## App icons

Place your icons in `electron/assets/`:
- `icon.icns` — macOS (512×512 recommended)
- `icon.ico` — Windows (256×256 recommended)
- `icon.png` — Linux + fallback (512×512)
- `tray-icon.png` — System tray (16×16 or 22×22 @2x)

Generate from a PNG: https://www.icoconverter.com/

## Notes

- The packaged app bundles the Python venv — users don't need Python installed
- Ollama must still be installed and running separately (ollama serve)
- Voice features require microphone permission (granted by OS on first use)
- Data is stored in `~/Library/Application Support/Phoenix AI/data/` (macOS)
  or `%APPDATA%\Phoenix AI\data\` (Windows)
