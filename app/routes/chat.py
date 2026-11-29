"""Chat endpoints supporting General Intelligence & Isolated Company Workspaces."""
from fastapi import APIRouter, Depends, HTTPException

from app.orchestrator import JarvisOrchestrator
from app.schemas import AgentStep, ChatRequest, ChatResponse
from app.security import declare_openapi_auth

router = APIRouter(dependencies=[Depends(declare_openapi_auth)])


@router.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(payload: ChatRequest):
    prompt = payload.resolved_prompt
    if not prompt:
        raise HTTPException(status_code=400, detail="Message prompt cannot be empty.")

    history = [{"role": m.role, "content": m.content} for m in payload.history]
    workspace_id = (
        payload.workspace_id.strip()
        if payload.workspace_id and payload.workspace_id.strip() not in ("", "general")
        else None
    )

    try:
        orchestrator = JarvisOrchestrator()
        result = await orchestrator.run(
            prompt=prompt,
            history=history,
            workspace_id=workspace_id,
            is_auto_brief=False,
        )
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"R.A.M.I Orchestrator error: {exc}") from exc

    return ChatResponse(
        reply=result["reply"],
        orchestrator_model=result["orchestrator_model"],
        worker_model=result["worker_model"],
        agents_used=result.get("agents_used", []),
        steps=[AgentStep(**s) for s in result.get("steps", [])],
        workspace_id=workspace_id,
        computed_metrics=result.get("computed_metrics") or {},
        clarifying_questions=result.get("clarifying_questions") or [],
        generated_files=result.get("generated_files") or [],
    )
