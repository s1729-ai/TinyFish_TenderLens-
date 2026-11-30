"""TinyFish Agent Run management and real-time SSE streaming endpoints."""
from __future__ import annotations

import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.database import get_db
from app.services.tinyfish_service import TinyFishAPIError, get_event_bus, get_tinyfish_service

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.get("")
def list_agent_runs():
    runs = get_db().find_all("agent_runs")
    runs.sort(key=lambda r: r.get("started_at", ""), reverse=True)
    return {"runs": runs}


@router.get("/{run_id}")
def get_agent_run(run_id: str):
    run = get_db().find_one("agent_runs", {"run_id": run_id})
    if not run:
        raise HTTPException(status_code=404, detail="Agent run not found")
    return {"run": run}


@router.get("/{run_id}/stream")
async def stream_agent_run(run_id: str):
    db = get_db()
    run = db.find_one("agent_runs", {"run_id": run_id})
    if not run:
        raise HTTPException(status_code=404, detail="Agent run not found")

    bus = get_event_bus()

    async def event_generator():
        # If run already finished before client connected and bus has no history, emit snapshot
        if run.get("status") in ("COMPLETED", "FAILED", "CANCELLED") and not bus._history.get(run_id):
            snapshot = {
                "type": "RUN_FINISHED" if run["status"] == "COMPLETED" else "RUN_FAILED",
                "run_id": run_id,
                "status": run["status"],
                "progress_percent": run.get("progress_percent", 100),
                "results": run.get("results"),
                "error": run.get("error"),
                "streaming_url": run.get("streaming_url"),
            }
            yield f"data: {json.dumps(snapshot)}\n\n"
            return

        async for ev in bus.subscribe(run_id):
            yield f"data: {json.dumps(ev)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/{run_id}/cancel")
async def cancel_agent_run(run_id: str):
    try:
        updated = await get_tinyfish_service().cancel_run(run_id)
        return {"run": updated}
    except TinyFishAPIError as exc:
        raise HTTPException(status_code=exc.status_code or 400, detail=str(exc)) from exc
