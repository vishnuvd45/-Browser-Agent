"""FastAPI server for the browser agent."""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from src.agent import BrowserAgent
from src.api.schemas import HealthResponse, RunRequest, RunResponse

app = FastAPI(
    title="Browser Agent API",
    description="Autonomous Browser Agent — Goal-Driven Web Navigation",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Track running sessions
_active_sessions: dict[str, dict[str, Any]] = {}


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse()


@app.post("/run", response_model=RunResponse)
async def run_agent(request: RunRequest):
    """Start an agent run and return the result."""
    agent = BrowserAgent(
        model=request.model,
        headless=request.headless,
        max_steps=request.max_steps,
    )

    try:
        result = await agent.run(
            goal=request.goal,
            starting_url=request.starting_url,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return RunResponse(
        success=result.success,
        goal=result.goal,
        result=result.result,
        extracted_data=result.extracted_data,
        steps_taken=result.steps_taken,
        duration_seconds=result.duration_seconds,
        report_path=result.report_path,
        failure_reason=result.failure_reason,
        session_id=result.session_id,
    )


@app.get("/report/{session_id}")
async def get_report(session_id: str):
    """Get the HTML report for a session."""
    from pathlib import Path
    report_path = Path("reports") / f"session_{session_id}.html"
    if not report_path.exists():
        raise HTTPException(status_code=404, detail="Report not found")
    return FileResponse(str(report_path), media_type="text/html")


def start_server(host: str = "0.0.0.0", port: int = 8000):
    """Start the FastAPI server."""
    import uvicorn
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    start_server()
