# 🔥 Project Phoenix

> A local-first, modular AI operating system. Chat, remember, research, code, plan — all on your machine. No cloud. No API keys. No data leaving.

![Phase](https://img.shields.io/badge/Phase-7%20Complete-FF6B35?style=flat-square)
![Tests](https://img.shields.io/badge/Tests-125%20passing-4ADE80?style=flat-square)
![Stack](https://img.shields.io/badge/Stack-FastAPI%20%2B%20React%20%2B%20Ollama-60A5FA?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-A78BFA?style=flat-square)

---

## What is Phoenix?

Phoenix is **not** a chatbot wrapper. It is a personal AI operating system that runs entirely on your machine:

- **Local-first** — powered by [Ollama](https://ollama.com). Zero cloud dependency. Zero data leakage.
- **Multi-agent** — 5 specialist agents (Jarvis, Coder, Researcher, Planner, Writer) with smart routing and delegation.
- **Persistent memory** — remembers your goals, preferences, projects, and conversation history across sessions using SQLite + ChromaDB.
- **RAG pipeline** — upload PDFs, notes, textbooks. Phoenix answers questions grounded in your own documents.
- **Tool use** — reads/writes files, runs terminal commands, searches the web, analyzes git repos.
- **Productivity layer** — projects, tasks, notes, journal, goals — all AI-integrated.
- **Global search** — ⌘K search across conversations, memories, notes, tasks, and goals simultaneously.
- **Export** — download any conversation as Markdown, JSON, or plain text.

---

## Architecture

```
┌─────────────────────────────────────────────────┐
│          React Frontend  (Vite + Tailwind)       │
│  Chat · Agents · Memory · Knowledge · Projects  │
│  Tasks · Notes · Goals · Tools · Settings       │
└────────────────────┬────────────────────────────┘
                     │  REST + WebSocket
┌────────────────────▼────────────────────────────┐
│             FastAPI Backend  (Python)            │
│                                                 │
│  ┌──────────────────────────────────────────┐   │
│  │           Agent Orchestrator             │   │
│  │  Jarvis · Coder · Researcher             │   │
│  │  Planner · Writer                        │   │
│  └─────────────┬────────────────────────────┘   │
│                │ concurrent                      │
│  ┌─────────────▼────────────────────────────┐   │
│  │   Memory (SQLite+ChromaDB)               │   │
│  │   RAG Pipeline (chunker+embedder+chroma) │   │
│  │   Tool Engine  (file/terminal/git/web)   │   │
│  └─────────────┬────────────────────────────┘   │
│                │                                │
│  ┌─────────────▼────────────────────────────┐   │
│  │         Ollama  (local models)           │   │
│  │   qwen3:8b · deepseek-coder · llama3    │   │
│  └──────────────────────────────────────────┘   │
└─────────────────────────────────────────────────┘
                     │
         ┌───────────▼────────────┐
         │   SQLite + ChromaDB   │
         │   Uploads  Workspace  │
         └───────────────────────┘
```

---

## Quick Start

### 1. Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.11+ | [python.org](https://python.org) |
| Node.js | 18+ | [nodejs.org](https://nodejs.org) |
| Ollama | Latest | [ollama.com](https://ollama.com) |

### 2. Install models

```bash
ollama pull qwen3:8b              # General assistant (4.7GB)
ollama pull deepseek-coder:latest # Coder agent (776MB)
ollama pull nomic-embed-text      # Embeddings for RAG + memory
```

### 3. Install Phoenix

```bash
git clone https://github.com/yourusername/project-phoenix.git
cd project-phoenix
make install
```

### 4. Configure

```bash
cp backend/.env.example backend/.env
# Defaults work out of the box — edit only if Ollama runs on a non-standard port
```

### 5. Run

Open two terminals:

```bash
# Terminal 1
make backend     # → http://localhost:8000

# Terminal 2
make frontend    # → http://localhost:5173
```

Open **http://localhost:5173** — the onboarding wizard checks your setup automatically.

---

## Agents

| Agent | Model | Best For |
|-------|-------|----------|
| 🔥 **Jarvis** | qwen3:8b | General Q&A, delegation, everyday tasks |
| 💻 **Coder** | deepseek-coder | Code gen, debugging, review, git analysis |
| 🔍 **Researcher** | qwen3:8b | Web search, source synthesis, reports |
| 📋 **Planner** | qwen3:8b | Tasks, goals, project breakdown, journal |
| ✍️ **Writer** | qwen3:8b | Essays, READMEs, docs, blog posts |

Switch agents from the top-left dropdown or the `/agents` page. The orchestrator auto-routes when confidence is high enough.

---

## Features by Phase

| Phase | Feature | Status |
|-------|---------|--------|
| 1 | FastAPI backend, Ollama adapter, 5 agents, streaming WebSocket, React UI | ✅ |
| 2 | Memory system (SQLite + ChromaDB), tool engine (file/terminal/git/web) | ✅ |
| 3 | RAG pipeline — PDF/DOCX/MD ingest, chunking, embedding, semantic retrieval | ✅ |
| 4 | Projects, Tasks, Notes, Journal, Goals with AI breakdown + milestones | ✅ |
| 5 | Global search (⌘K), conversation export, onboarding wizard, error boundaries | ✅ |
| 6 | Voice input (Whisper STT), voice output (Piper TTS), Electron desktop app | ✅ |
| 7 | Browser automation (Playwright), Email (IMAP/SMTP), Calendar (CalDAV/.ics), PWA | ✅ |
| 6 | Voice input (Whisper), Electron packaging, browser automation | ⏳ |
| 7 | Mobile PWA, multi-user, email/calendar integration | ⏳ |

---

## API Reference

**Base:** `http://localhost:8000/api/v1` · **Docs:** `http://localhost:8000/docs`

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/chat` | Single-turn chat |
| `WS` | `/chat/ws` | Streaming chat |
| `GET` | `/chat/conversations` | List history |
| `GET` | `/chat/conversations/{id}/export?format=markdown\|json\|txt` | Export conversation |
| `POST` | `/chat/conversations/{id}/title` | AI-generate title |
| `GET` | `/search?q=...` | Global search |
| `GET/POST/PUT/DELETE` | `/memory` | Memory CRUD + search |
| `POST` | `/knowledge/upload` | Upload document |
| `GET` | `/knowledge/{id}/status` | SSE ingestion progress |
| `POST` | `/knowledge/query` | RAG query |
| `CRUD` | `/projects`, `/tasks`, `/notes`, `/goals` | Productivity |
| `GET` | `/tools` | List available tools |
| `GET` | `/settings/health` | System health |

---

## Project Structure

```
project-phoenix/
├── backend/app/
│   ├── agents/          # BaseAgent + 5 specialists + orchestrator
│   ├── api/v1/          # 12 route modules
│   ├── llm/             # Ollama client + model router
│   ├── memory/          # 3-layer memory manager
│   ├── rag/             # Chunker + ingestor + embedder + retriever + pipeline
│   ├── tools/           # 13 tools across file/terminal/git/web/code
│   ├── models/          # 10 SQLAlchemy tables
│   └── main.py          # FastAPI app
│
├── frontend/src/
│   ├── pages/           # 10 pages (Chat, Agents, Memory, Tools, Knowledge,
│   │                    #           Projects, Tasks, Notes, Goals, Settings)
│   ├── components/      # 20+ components across chat/layout/memory/knowledge/
│   │                    #   productivity/search/onboarding/shared
│   ├── store/           # 4 Zustand stores
│   ├── api/             # 8 typed API clients
│   └── hooks/           # useDebounce, useLocalStorage, useKeyboard, useAutoSave
│
└── tests/               # 72 tests across 5 phases
```

---

## Development

```bash
make install    # Install all dependencies
make backend    # Start FastAPI (hot reload)
make frontend   # Start Vite (HMR)
make test       # Run 72 backend tests
make clean      # Remove caches
```

---

## Tech Stack

**Backend:** FastAPI · SQLAlchemy (async) · Ollama · ChromaDB · PyMuPDF · python-docx · DuckDuckGo Search · GitPython · loguru

**Frontend:** React 18 · TypeScript · Vite · Tailwind CSS · Zustand · react-markdown · react-syntax-highlighter · lucide-react

---

*Built as a portfolio project demonstrating full-stack AI application architecture.*
