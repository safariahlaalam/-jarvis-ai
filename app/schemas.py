"""Pydantic request/response schemas for R.A.M.I Consulting & Workspace API."""
from typing import Any
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str | None = None
    prompt: str | None = None
    history: list[ChatMessage] = Field(default_factory=list)
    workspace_id: str | None = None

    @property
    def resolved_prompt(self) -> str:
        return (self.message or self.prompt or "").strip()


class AgentStep(BaseModel):
    agent: str
    model: str = ""
    instruction: str = ""
    output: str = ""


class ChatResponse(BaseModel):
    reply: str
    orchestrator_model: str
    worker_model: str
    agents_used: list[str] = Field(default_factory=list)
    steps: list[AgentStep] = Field(default_factory=list)
    workspace_id: str | None = None
    computed_metrics: dict[str, Any] = Field(default_factory=dict)
    clarifying_questions: list[str] = Field(default_factory=list)
    generated_files: list[dict[str, str]] = Field(default_factory=list)


class WorkspaceCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=140)
    description: str = Field(default="", max_length=1500)
    industry: str = Field(default="general", max_length=80)
    location: str = Field(default="العراق", max_length=80)
    currency: str = Field(default="IQD", max_length=16)
    status: str = Field(default="active", max_length=32)


class WorkspaceResponse(BaseModel):
    id: str
    name: str
    description: str = ""
    industry: str = "general"
    location: str = "العراق"
    currency: str = "IQD"
    status: str = "active"
    reports_count: int = 0
    messages_count: int = 0
    created_at: str | None = None
