"""
ASSIST OS — FastAPI App Bootstrapper v4.0.0
Enterprise-grade agentic AI Operating System with production-ready features:
SSE telemetry, Smart Memory, Multi-agent orchestration, Dynamic model routing,
Execution adapters, Fine-tuning stack, and comprehensive observability.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Any

from src.core.config import settings
from src.core.database import engine, Base

# Domain routers
from src.auth.router import router as auth_router
from src.posts.router import router as posts_router

# New v3 routers
from src.telemetry.router import router as telemetry_router
from src.agents.router import router as agents_router
from src.memory.router import router as memory_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ ASSIST OS v4.0.0 — Enterprise-grade agentic AI OS online.")
    print("📊 Telemetry: Enabled | 🧠 Memory: Enabled | 🤖 Agents: Enabled")
    print("🔐 Auth: Enabled | 📈 Prometheus: Ready | 🔍 Tracing: Available")
    yield
    await engine.dispose()
    print("🔴 ASSIST OS v4.0.0 shut down cleanly.")


SHOW_DOCS_IN = {"local", "staging"}
app_kwargs: dict[str, Any] = {
    "title": "ASSIST OS v4.0.0",
    "description": (
        "Enterprise-grade agentic AI Operating System. "
        "Features: Multi-agent orchestration · Smart memory · Dynamic model routing · "
        "Real-time telemetry · Execution adapters · Fine-tuning pipeline · Connector ecosystem."
    ),
    "version": "4.0.0",
    "lifespan": lifespan,
}
if settings.ENVIRONMENT not in SHOW_DOCS_IN:
    app_kwargs["openapi_url"] = None

app = FastAPI(**app_kwargs)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register all routers ──────────────────────────────────────────────────────
app.include_router(auth_router)
app.include_router(posts_router)
app.include_router(telemetry_router)
app.include_router(agents_router)
app.include_router(memory_router)


# ── Model Router endpoints ────────────────────────────────────────────────────
model_router = APIRouter(prefix="/models", tags=["Model Router"])


class ModelChatRequest(BaseModel):
    prompt: str
    system: str = ""
    provider: str = "auto"


@model_router.post("/chat")
async def model_chat(req: ModelChatRequest):
    """Routes to best available LLM provider. 'auto' = smart fallback chain."""
    from src.models.router import route
    return await route(req.prompt, req.system, req.provider)


@model_router.get("/status")
async def model_status():
    """Lists all configured LLM providers and their availability."""
    from src.models.router import provider_status
    return {"providers": provider_status()}


app.include_router(model_router)


# ── Workflow endpoints ────────────────────────────────────────────────────────
workflow_router = APIRouter(prefix="/workflows", tags=["Workflows"])


class SupervisorRequest(BaseModel):
    goal: str
    provider: str = "ollama"


@workflow_router.post("/supervisor")
async def run_supervisor(req: SupervisorRequest):
    """Full LangGraph supervisor pipeline: memory → plan → code → execute → store."""
    from src.workflows.langgraph_supervisor import run_supervisor_simple
    return await run_supervisor_simple(req.goal, req.provider)


@workflow_router.post("/scrape")
async def scrape_url(url: str):
    """Browser automation scraper via Playwright."""
    from src.execution.adapters import BrowserExecutor
    browser = BrowserExecutor()
    return await browser.scrape(url)


@workflow_router.post("/terminal")
async def run_terminal(command: str):
    """Allowlisted terminal command executor."""
    from src.execution.adapters import TerminalExecutor
    terminal = TerminalExecutor()
    return await terminal.run(command)


app.include_router(workflow_router)


# ── Agent Registry endpoints ──────────────────────────────────────────────────
registry_router = APIRouter(prefix="/registry", tags=["Agent Registry"])


@registry_router.get("/providers")
async def list_agent_providers():
    from src.agents.registry import registry
    return {"providers": registry.list_providers()}


@registry_router.post("/dispatch")
async def dispatch_agent(provider: str, task: str):
    from src.agents.registry import registry
    return await registry.dispatch(provider, task)


app.include_router(registry_router)


# ── Connector endpoints ───────────────────────────────────────────────────────
connector_router = APIRouter(prefix="/connectors", tags=["Connectors"])


@connector_router.post("/github/ingest")
async def ingest_github(owner: str, repo: str, branch: str = "main", collection: str = "github"):
    from src.connectors.github import ingest_github_repo
    return await ingest_github_repo(owner, repo, branch, collection)


@connector_router.post("/gdrive/ingest")
async def ingest_gdrive(file_id: str, access_token: str, collection: str = "gdrive"):
    from src.connectors.google_drive import ingest_google_drive_file
    return await ingest_google_drive_file(file_id, collection, access_token)


app.include_router(connector_router)


# ── Training endpoints ────────────────────────────────────────────────────────
training_router = APIRouter(prefix="/training", tags=["Fine-Tuning"])


@training_router.post("/export")
async def export_training_data(collection: str = "episodic"):
    from src.training.finetune import export_episodic_memory_to_jsonl
    return await export_episodic_memory_to_jsonl(collection)


@training_router.post("/axolotl/config")
async def axolotl_config(base_model: str = "mistralai/Mistral-7B-v0.1"):
    from src.training.finetune import generate_axolotl_config
    return generate_axolotl_config(base_model)


@training_router.post("/unsloth/script")
async def unsloth_script(model: str = "unsloth/llama-3-8b-bnb-4bit", epochs: int = 3):
    from src.training.finetune import generate_unsloth_script
    return generate_unsloth_script(model_name=model, epochs=epochs)


app.include_router(training_router)


# ── Admin API ─────────────────────────────────────────────────────────────────
admin_router = APIRouter(prefix="/admin", tags=["Admin"])


@admin_router.get("/overview")
async def admin_overview():
    """Master system overview for the admin dashboard."""
    import psutil
    from src.models.router import provider_status
    from src.agents.registry import registry
    from src.memory.retrieval import list_collections

    cpu = psutil.cpu_percent(interval=0.3)
    ram = psutil.virtual_memory()

    return {
        "system": {
            "cpu": cpu,
            "ram_percent": ram.percent,
            "ram_used_gb": round(ram.used / 1024**3, 1),
            "ram_total_gb": round(ram.total / 1024**3, 1),
            "disk_free_gb": round(psutil.disk_usage("/").free / 1024**3, 1),
            "processes": len(psutil.pids()),
        },
        "models": provider_status(),
        "agents": registry.list_providers(),
        "memory_collections": list_collections(),
        "version": "4.0.0",
        "architecture": "enterprise-grade agentic AI",
        "features": ["SSE-telemetry", "multi-agent", "smart-memory", "model-routing"],
    }


app.include_router(admin_router)


# ── Health ────────────────────────────────────────────────────────────────────
@app.get("/", tags=["Health"])
async def root():
    return {
        "status": "operational",
        "version": "4.0.0",
        "service": "ASSIST OS",
        "architecture": "enterprise-grade agentic AI OS",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint for container orchestration (Docker, Kubernetes)"""
    return {
        "status": "healthy",
        "version": "4.0.0",
        "timestamp": __import__("time").time(),
    }


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}
