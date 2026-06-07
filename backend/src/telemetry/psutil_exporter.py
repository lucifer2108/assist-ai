"""
ASSIST OS — Real-Time SSE Telemetry Exporter (Step 2)
Replaces polling with Server-Sent Events. Streams CPU, RAM, disk I/O,
network throughput, swap, GPU (if available), and process counts.
"""
import asyncio
import json
import time
import psutil
from typing import AsyncGenerator

try:
    import GPUtil
    GPU_AVAILABLE = True
except ImportError:
    GPU_AVAILABLE = False


def _get_gpu_stats() -> list[dict]:
    if not GPU_AVAILABLE:
        return []
    try:
        gpus = GPUtil.getGPUs()
        return [
            {
                "id": g.id,
                "name": g.name,
                "load": round(g.load * 100, 1),
                "memory_used": round(g.memoryUsed, 1),
                "memory_total": round(g.memoryTotal, 1),
                "temperature": g.temperature,
            }
            for g in gpus
        ]
    except Exception:
        return []


def _collect_metrics() -> dict:
    cpu = psutil.cpu_percent(interval=None)
    cpu_per_core = psutil.cpu_percent(percpu=True)
    ram = psutil.virtual_memory()
    swap = psutil.swap_memory()
    disk = psutil.disk_usage("/")

    try:
        disk_io = psutil.disk_io_counters()
        net_io = psutil.net_io_counters()
    except Exception:
        disk_io = None
        net_io = None

    procs = len(psutil.pids())

    return {
        "timestamp": time.time(),
        "cpu": {
            "total": cpu,
            "per_core": cpu_per_core,
            "cores": len(cpu_per_core),
            "freq_mhz": round(psutil.cpu_freq().current, 0) if psutil.cpu_freq() else 0,
        },
        "ram": {
            "percent": ram.percent,
            "used_gb": round(ram.used / 1024**3, 2),
            "total_gb": round(ram.total / 1024**3, 2),
            "available_gb": round(ram.available / 1024**3, 2),
        },
        "swap": {
            "percent": swap.percent,
            "used_gb": round(swap.used / 1024**3, 2),
            "total_gb": round(swap.total / 1024**3, 2),
        },
        "disk": {
            "percent": disk.percent,
            "free_gb": round(disk.free / 1024**3, 1),
            "total_gb": round(disk.total / 1024**3, 1),
            "read_mb": round(disk_io.read_bytes / 1024**2, 1) if disk_io else 0,
            "write_mb": round(disk_io.write_bytes / 1024**2, 1) if disk_io else 0,
        },
        "network": {
            "sent_mb": round(net_io.bytes_sent / 1024**2, 1) if net_io else 0,
            "recv_mb": round(net_io.bytes_recv / 1024**2, 1) if net_io else 0,
            "packets_sent": net_io.packets_sent if net_io else 0,
            "packets_recv": net_io.packets_recv if net_io else 0,
        },
        "processes": procs,
        "gpu": _get_gpu_stats(),
        "node": "Ubuntu Primary Brain",
        "status": "online",
    }


async def sse_telemetry_stream(interval: float = 2.0) -> AsyncGenerator[str, None]:
    """
    Async generator that yields SSE-formatted metric payloads.
    Format: 'data: {json}\\n\\n' as required by the SSE spec.
    """
    # Warm up psutil (first call returns 0.0)
    psutil.cpu_percent(interval=None)
    await asyncio.sleep(0.5)

    while True:
        try:
            metrics = _collect_metrics()
            payload = json.dumps(metrics)
            yield f"data: {payload}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'status': 'error', 'error': str(e)})}\n\n"
        await asyncio.sleep(interval)
