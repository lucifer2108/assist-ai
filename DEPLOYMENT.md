# ASSIST OS v4.0.0 — Deployment Guide

## Overview

ASSIST OS v4.0.0 is an enterprise-grade, local-first agentic AI operating system with production-ready deployment configurations.

## Quick Deployment with Docker Compose

### Prerequisites

- Docker & Docker Compose installed
- 4GB+ RAM recommended
- 10GB+ disk space

### Steps

1. **Clone and configure**
   ```bash
   cd assist-ai
   cp backend/.env.example backend/.env
   # Edit backend/.env with your API keys
   ```

2. **Start all services**
   ```bash
   docker-compose up --build
   ```

3. **Access services**
   - API: http://localhost:8000
   - API Docs: http://localhost:8000/docs
   - Admin Dashboard: http://localhost:8001
   - Prometheus Metrics: http://localhost:9090
   - Database: localhost:5432 (PostgreSQL)
   - Cache: localhost:6379 (Redis)

## Modular Architecture

### Core Services

- **FastAPI Backend** (`src/main.py`)
  - Multi-router architecture
  - Real-time SSE telemetry
  - Model routing and agent dispatch
  - Memory management and retrieval

### Key Modules

1. **Memory System** (`src/memory/`)
   - ChromaDB vector storage
   - Intelligent chunking strategies
   - Multi-collection support

2. **Agent Orchestration** (`src/agents/`)
   - Registry pattern for providers
   - Support for Devika, OpenHands, OpenDAN
   - Fallback chain routing

3. **Model Router** (`src/models/`)
   - Dynamic provider selection
   - Support for Groq, Gemini, GitHub, OpenRouter, HuggingFace, Ollama
   - Automatic fallback on failure

4. **Connectors** (`src/connectors/`)
   - GitHub repository ingestion
   - Google Drive document ingestion
   - Extensible interface for new sources

5. **Execution Adapters** (`src/execution/`)
   - Sandbox code execution (Docker/subprocess)
   - Browser automation (Playwright)
   - Terminal command execution (allowlist-based)

6. **Real-time Telemetry** (`src/core/telemetry.py` + `src/telemetry/`)
   - SSE-based metrics stream
   - CPU, RAM, disk, network monitoring
   - Keep-alive pings for proxy compatibility

## Environment Configuration

Edit `backend/.env` to configure:

### Required
- `AUTH_JWT_SECRET` - Long random string (min 32 chars)
- Choose at least one LLM provider:
  - `GROQ_API_KEY` (recommended for speed)
  - `GEMINI_API_KEY`
  - `GITHUB_TOKEN` (for GitHub Models)
  - Or run Ollama locally

### Optional
- `GITHUB_ACCESS_TOKEN` - For repo ingestion
- `GOOGLE_CREDENTIALS_JSON` - For Drive ingestion
- `DEVIKA_URL`, `OPENHANDS_URL`, `OPENDAN_URL` - For agent providers

## Local Development

### Without Docker

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
# Configure .env with your settings

# Start dev server with auto-reload
uvicorn src.main:app --reload --port 8000
```

### Frontend Development

```bash
# Serve frontend locally
cd frontend
npx http-server . -p 8001
# or
python -m http.server 8001
```

## Production Deployment

### Docker Compose (Recommended)

1. Update `backend/.env` with production settings
2. Configure `ENVIRONMENT=production` in `.env`
3. Set strong `AUTH_JWT_SECRET`
4. Run: `docker-compose up -d`

### Manual Deployment

For Kubernetes, AWS, etc.:
1. Build image: `docker build -t assist-os:4.0.0 ./backend`
2. Push to registry
3. Deploy with environment variables from `.env`
4. Ensure PostgreSQL and Redis are accessible

## Monitoring

### Prometheus Metrics

Access at http://localhost:9090

Pre-configured to scrape:
- FastAPI metrics
- System metrics (via `/metrics` endpoint)

### Health Checks

- **API**: `GET /health` returns `{"status": "healthy"}`
- **Database**: Automatic health check in docker-compose
- **Redis**: Automatic health check in docker-compose

## API Documentation

Interactive API docs available at: http://localhost:8000/docs

Key endpoints:
- `/` - Root/status
- `/health` - Health check
- `/models/chat` - LLM chat endpoint
- `/models/status` - Available providers
- `/agents/providers` - Agent status
- `/agents/dispatch` - Run agent task
- `/memory/remember` - Store content
- `/memory/retrieve` - Query memory
- `/telemetry/stream` - Real-time metrics (SSE)

## Troubleshooting

### Port Conflicts
- API: 8000
- Admin: 8001
- Prometheus: 9090
- PostgreSQL: 5432
- Redis: 6379

Modify `docker-compose.yml` if needed.

### Database Issues
```bash
# Check PostgreSQL container
docker logs assist-os-db

# Reset database (caution!)
docker-compose down -v
docker-compose up --build
```

### LLM Provider Not Working
1. Verify API key in `.env`
2. Check provider availability: `GET /models/status`
3. Monitor at `http://localhost:9090` (Prometheus)

## What's New in v4.0.0

- ✅ Docker & Docker Compose support
- ✅ Prometheus integration for observability
- ✅ OpenTelemetry support (optional)
- ✅ Enhanced health checks
- ✅ Production-ready configuration
- ✅ Improved error handling
- ✅ Better logging and tracing

## Support

For issues, feature requests, or contributions, visit the project repository.
