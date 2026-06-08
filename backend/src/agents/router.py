"""ASSIST OS v4.0.0 — Agents Router"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from src.agents.registry import registry

router = APIRouter(prefix="/agents", tags=["Agents"])


class TaskRequest(BaseModel):
    provider: str
    task: str
    context: Optional[Dict[str, Any]] = None


class TaskResponse(BaseModel):
    task_id: str
    provider: str
    status: str
    result: Optional[Dict[str, Any]] = None


@router.get("/providers")
async def list_providers():
    """List all available agent providers and their status."""
    return {"providers": registry.list_providers()}


@router.post("/dispatch")
async def dispatch_task(req: TaskRequest):
    """
    Dispatch a task to a specific agent provider.
    Supports: devika, openhands, opendan
    """
    result = await registry.dispatch(req.provider, req.task, req.context)
    return {
        "task_id": f"task_{req.provider}_{hash(req.task) % 10000}",
        "provider": req.provider,
        "status": "completed" if "error" not in result else "failed",
        "result": result,
    }


@router.get("/status/{provider}")
async def get_provider_status(provider: str):
    """Get the status and availability of a specific agent provider."""
    p = registry.get(provider)
    if not p:
        raise HTTPException(status_code=404, detail=f"Provider '{provider}' not found")
    return {
        "provider": provider,
        "name": p.name,
        "available": p.is_available(),
    }
