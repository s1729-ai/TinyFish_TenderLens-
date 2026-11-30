"""Reusable TinyFish Web Agent API client and real-time SSE event bus."""
from __future__ import annotations

import asyncio
import json
import logging
import uuid
from typing import Any, AsyncGenerator, Callable, Coroutine, Dict, List, Optional

import httpx
from pydantic import BaseModel, ValidationError

from app.config import get_settings
from app.database import get_db
from app.models.schemas import AgentActionLog, AgentRunRecord, utc_now_iso

logger = logging.getLogger("tenderlens.tinyfish")


class TinyFishAPIError(Exception):
    def __init__(self, message: str, status_code: Optional[int] = None, error_code: Optional[str] = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code


class TinyFishRunRequest(BaseModel):
    url: str
    goal: str
    browser_profile: str = "lite"
    proxy_config: Optional[Dict[str, Any]] = None


class RunEventBus:
    """In-memory pub/sub for streaming real-time agent events to connected UI clients."""

    def __init__(self) -> None:
        self._subscribers: Dict[str, List[asyncio.Queue]] = {}
        self._history: Dict[str, List[Dict[str, Any]]] = {}

    def publish(self, run_id: str, event: Dict[str, Any]) -> None:
        self._history.setdefault(run_id, []).append(event)
        for queue in self._subscribers.get(run_id, []):
            queue.put_nowait(event)

    async def subscribe(self, run_id: str) -> AsyncGenerator[Dict[str, Any], None]:
        queue: asyncio.Queue = asyncio.Queue()
        self._subscribers.setdefault(run_id, []).append(queue)
        try:
            # Replay any buffered events from the start of the run
            for past in list(self._history.get(run_id, [])):
                yield past
                if past.get("type") in ("RUN_FINISHED", "RUN_FAILED"):
                    return
            while True:
                event = await queue.get()
                yield event
                if event.get("type") in ("RUN_FINISHED", "RUN_FAILED"):
                    break
        finally:
            subs = self._subscribers.get(run_id, [])
            if queue in subs:
                subs.remove(queue)


_event_bus = RunEventBus()


def get_event_bus() -> RunEventBus:
    return _event_bus


class TinyFishService:
    """Service layer wrapping official TinyFish Web Agent REST & SSE endpoints."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def _headers(self) -> Dict[str, str]:
        api_key = self.settings.tinyfish_api_key.strip()
        if not api_key:
            raise TinyFishAPIError("TINYFISH_API_KEY is not configured on the backend.", status_code=401, error_code="MISSING_API_KEY")
        return {
            "X-API-Key": api_key,
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        }

    def is_configured(self) -> bool:
        return bool(self.settings.tinyfish_api_key.strip())

    def create_run_record(self, task: str, task_type: str, website: str) -> AgentRunRecord:
        run = AgentRunRecord(
            run_id=f"tl_run_{uuid.uuid4().hex[:12]}",
            task=task,
            task_type=task_type,
            status="PENDING",
            website=website,
            actions=[
                AgentActionLog(
                    action="Initialized Agent Run",
                    detail=f"Prepared TinyFish web agent task for {website}",
                    website=website,
                    event_type="INITIALIZED",
                )
            ],
            progress_percent=5,
        )
        get_db().upsert_one("agent_runs", {"run_id": run.run_id}, run.model_dump())
        get_event_bus().publish(
            run.run_id,
            {
                "type": "INITIALIZED",
                "run_id": run.run_id,
                "status": run.status,
                "website": website,
                "message": f"Initialized TinyFish agent for {website}",
                "progress_percent": 5,
                "timestamp": utc_now_iso(),
            },
        )
        return run

    def append_action(
        self,
        run_id: str,
        action: str,
        detail: str,
        website: Optional[str] = None,
        event_type: str = "PROGRESS",
        progress_percent: Optional[int] = None,
        status: Optional[str] = None,
        streaming_url: Optional[str] = None,
        tinyfish_run_id: Optional[str] = None,
    ) -> None:
        db = get_db()
        existing = db.find_one("agent_runs", {"run_id": run_id})
        if not existing:
            return
        log_entry = AgentActionLog(
            action=action,
            detail=detail,
            website=website or existing.get("website"),
            event_type=event_type,
        ).model_dump()
        existing.setdefault("actions", []).append(log_entry)
        existing["num_of_steps"] = len(existing["actions"])
        if progress_percent is not None:
            existing["progress_percent"] = progress_percent
        if status is not None:
            existing["status"] = status
        if streaming_url is not None:
            existing["streaming_url"] = streaming_url
        if tinyfish_run_id is not None:
            existing["tinyfish_run_id"] = tinyfish_run_id
        db.upsert_one("agent_runs", {"run_id": run_id}, existing)
        get_event_bus().publish(
            run_id,
            {
                "type": event_type,
                "run_id": run_id,
                "tinyfish_run_id": existing.get("tinyfish_run_id"),
                "status": existing.get("status"),
                "website": website or existing.get("website"),
                "action": action,
                "detail": detail,
                "streaming_url": existing.get("streaming_url"),
                "progress_percent": existing.get("progress_percent", 0),
                "timestamp": log_entry["timestamp"],
            },
        )

    def complete_run(self, run_id: str, results: Any, is_simulated: bool = False) -> None:
        db = get_db()
        existing = db.find_one("agent_runs", {"run_id": run_id})
        if not existing:
            return
        existing["status"] = "COMPLETED"
        existing["results"] = results
        existing["is_simulated"] = is_simulated
        existing["progress_percent"] = 100
        existing["finished_at"] = utc_now_iso()
        existing.setdefault("actions", []).append(
            AgentActionLog(
                action="Run Completed",
                detail="Structured data extracted and validated.",
                website=existing.get("website"),
                event_type="COMPLETE",
            ).model_dump()
        )
        existing["num_of_steps"] = len(existing["actions"])
        db.upsert_one("agent_runs", {"run_id": run_id}, existing)
        get_event_bus().publish(
            run_id,
            {
                "type": "RUN_FINISHED",
                "run_id": run_id,
                "status": "COMPLETED",
                "progress_percent": 100,
                "is_simulated": is_simulated,
                "results": results,
                "timestamp": existing["finished_at"],
            },
        )

    def fail_run(self, run_id: str, error_message: str) -> None:
        db = get_db()
        existing = db.find_one("agent_runs", {"run_id": run_id})
        if not existing:
            return
        existing["status"] = "FAILED"
        existing["error"] = error_message
        existing["finished_at"] = utc_now_iso()
        existing.setdefault("actions", []).append(
            AgentActionLog(
                action="Run Failed",
                detail=error_message,
                website=existing.get("website"),
                event_type="ERROR",
            ).model_dump()
        )
        db.upsert_one("agent_runs", {"run_id": run_id}, existing)
        get_event_bus().publish(
            run_id,
            {
                "type": "RUN_FAILED",
                "run_id": run_id,
                "status": "FAILED",
                "error": error_message,
                "timestamp": existing["finished_at"],
            },
        )

    async def execute_sse_automation(
        self,
        tl_run_id: str,
        url: str,
        goal: str,
        browser_profile: str = "lite",
        progress_base: int = 15,
        progress_span: int = 65,
    ) -> Dict[str, Any]:
        """Execute a live TinyFish browser automation via POST /v1/automation/run-sse."""
        try:
            req_model = TinyFishRunRequest(
                url=url,
                goal=goal,
                browser_profile=browser_profile if browser_profile in ("lite", "stealth") else "lite",
            )
        except ValidationError as exc:
            raise TinyFishAPIError(f"Invalid TinyFish request payload: {exc}", status_code=400) from exc

        endpoint = f"{self.settings.tinyfish_base_url.rstrip('/')}/v1/automation/run-sse"
        headers = self._headers()
        timeout = httpx.Timeout(connect=20.0, read=float(self.settings.tinyfish_timeout_seconds), write=20.0, pool=20.0)

        self.append_action(
            tl_run_id,
            action="Connecting to TinyFish Web Agent",
            detail=f"Dispatching browser automation to {req_model.url}",
            website=req_model.url,
            event_type="DISPATCHING",
            progress_percent=progress_base,
            status="RUNNING",
        )

        step_count = 0
        final_result: Optional[Dict[str, Any]] = None
        tinyfish_run_id: Optional[str] = None
        streaming_url: Optional[str] = None

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                async with client.stream("POST", endpoint, headers=headers, json=req_model.model_dump(exclude_none=True)) as response:
                    if response.status_code == 401:
                        raise TinyFishAPIError("TinyFish API authentication failed (401). Verify TINYFISH_API_KEY.", status_code=401, error_code="INVALID_API_KEY")
                    if response.status_code == 403:
                        raise TinyFishAPIError("TinyFish API access denied (403).", status_code=403, error_code="FORBIDDEN")
                    if response.status_code == 429:
                        body = (await response.aread()).decode("utf-8", errors="ignore")
                        raise TinyFishAPIError(f"TinyFish rate / pending-run cap reached (429): {body}", status_code=429, error_code="RATE_LIMITED")
                    if response.status_code >= 400:
                        body = (await response.aread()).decode("utf-8", errors="ignore")
                        raise TinyFishAPIError(f"TinyFish API returned HTTP {response.status_code}: {body}", status_code=response.status_code)

                    async for raw_line in response.aiter_lines():
                        if not raw_line:
                            continue
                        line = raw_line.strip()
                        if not line.startswith("data:"):
                            continue
                        payload_str = line[5:].strip()
                        if not payload_str or payload_str == "[DONE]":
                            continue
                        try:
                            event = json.loads(payload_str)
                        except json.JSONDecodeError:
                            continue

                        ev_type = str(event.get("type", "")).upper()
                        if event.get("run_id") or event.get("runId"):
                            tinyfish_run_id = event.get("run_id") or event.get("runId")

                        if ev_type == "STARTED":
                            self.append_action(
                                tl_run_id,
                                action="Browser Session Started",
                                detail=f"TinyFish run {tinyfish_run_id or ''} allocated cloud browser for {req_model.url}",
                                website=req_model.url,
                                event_type="STARTED",
                                progress_percent=progress_base + 5,
                                tinyfish_run_id=tinyfish_run_id,
                            )
                        elif ev_type == "STREAMING_URL":
                            streaming_url = event.get("streaming_url") or event.get("streamingUrl")
                            self.append_action(
                                tl_run_id,
                                action="Live Browser Stream Ready",
                                detail=f"Live browser stream active for {req_model.url}",
                                website=req_model.url,
                                event_type="STREAMING_URL",
                                streaming_url=streaming_url,
                                tinyfish_run_id=tinyfish_run_id,
                            )
                        elif ev_type == "PROGRESS":
                            step_count += 1
                            purpose = event.get("purpose") or event.get("message") or event.get("action") or "Navigating page"
                            pct = min(progress_base + progress_span - 5, progress_base + 8 + step_count * 6)
                            self.append_action(
                                tl_run_id,
                                action="Agent Action",
                                detail=str(purpose),
                                website=req_model.url,
                                event_type="PROGRESS",
                                progress_percent=pct,
                                tinyfish_run_id=tinyfish_run_id,
                            )
                        elif ev_type == "HEARTBEAT":
                            continue
                        elif ev_type == "COMPLETE":
                            status_val = str(event.get("status", "COMPLETED")).upper()
                            if status_val in ("FAILED", "CANCELLED"):
                                err_info = event.get("error") or f"TinyFish run ended with status {status_val}"
                                raise TinyFishAPIError(str(err_info), status_code=502, error_code=status_val)
                            result_json = event.get("resultJson") or event.get("result_json") or event.get("result") or {}
                            if isinstance(result_json, str):
                                try:
                                    result_json = json.loads(result_json)
                                except json.JSONDecodeError:
                                    result_json = {"raw_text": result_json}
                            final_result = {
                                "tinyfish_run_id": tinyfish_run_id,
                                "streaming_url": streaming_url,
                                "result": result_json,
                                "steps": step_count,
                                "source_url": req_model.url,
                            }
                            self.append_action(
                                tl_run_id,
                                action="Extracted Website Data",
                                detail=f"Completed navigation on {req_model.url}",
                                website=req_model.url,
                                event_type="EXTRACTED",
                                progress_percent=progress_base + progress_span,
                                tinyfish_run_id=tinyfish_run_id,
                            )
        except httpx.TimeoutException as exc:
            raise TinyFishAPIError(f"TinyFish request timed out after {self.settings.tinyfish_timeout_seconds}s for {req_model.url}", status_code=504, error_code="TIMEOUT") from exc
        except httpx.RequestError as exc:
            raise TinyFishAPIError(f"Network error contacting TinyFish API: {exc}", status_code=502, error_code="NETWORK_ERROR") from exc

        if final_result is None:
            raise TinyFishAPIError(f"TinyFish stream closed without a COMPLETE event for {req_model.url}", status_code=502, error_code="INCOMPLETE_STREAM")
        return final_result

    async def get_run_status(self, tinyfish_run_id: str) -> Dict[str, Any]:
        endpoint = f"{self.settings.tinyfish_base_url.rstrip('/')}/v1/runs/{tinyfish_run_id}"
        headers = {"X-API-Key": self.settings.tinyfish_api_key.strip()}
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(endpoint, headers=headers)
            resp.raise_for_status()
            return resp.json()

    async def cancel_run(self, tl_run_id: str) -> Dict[str, Any]:
        db = get_db()
        run_doc = db.find_one("agent_runs", {"run_id": tl_run_id})
        if not run_doc:
            raise TinyFishAPIError(f"Run {tl_run_id} not found", status_code=404)
        tf_id = run_doc.get("tinyfish_run_id")
        if tf_id and self.is_configured():
            endpoint = f"{self.settings.tinyfish_base_url.rstrip('/')}/v1/runs/{tf_id}/cancel"
            headers = {"X-API-Key": self.settings.tinyfish_api_key.strip()}
            try:
                async with httpx.AsyncClient(timeout=15.0) as client:
                    await client.post(endpoint, headers=headers)
            except Exception as exc:
                logger.warning("Cancel remote run %s warning: %s", tf_id, exc)
        run_doc["status"] = "CANCELLED"
        run_doc["finished_at"] = utc_now_iso()
        db.upsert_one("agent_runs", {"run_id": tl_run_id}, run_doc)
        get_event_bus().publish(
            tl_run_id,
            {"type": "RUN_FAILED", "run_id": tl_run_id, "status": "CANCELLED", "error": "Cancelled by user", "timestamp": run_doc["finished_at"]},
        )
        return run_doc


_tinyfish_service: Optional[TinyFishService] = None


def get_tinyfish_service() -> TinyFishService:
    global _tinyfish_service
    if _tinyfish_service is None:
        _tinyfish_service = TinyFishService()
    return _tinyfish_service
