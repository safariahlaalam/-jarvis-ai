"""R.A.M.I Multi-Agent Financial & Business Intelligence Orchestrator for Jarvis."""
import asyncio
from dataclasses import dataclass
from html.parser import HTMLParser
import json
import os
import re
from typing import Any
import urllib.parse
import urllib.request
import uuid

import boto3
from botocore.config import Config
from openai import AsyncOpenAI, OpenAIError
import psycopg

DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_WORKER_MODEL = "qwen/qwen3.8-27b"

_FILE_TAG_RE = re.compile(
    r"\[FILE:\s*[^\]]+?\s*\].*?\[/FILE\]",
    re.DOTALL | re.IGNORECASE,
)


@dataclass(frozen=True)
class AgentEndpoint:
    role: str
    provider: str
    model: str
    base_url: str
    api_key: str


def _clean_text(text: str) -> str:
    """Remove hidden reasoning tags if returned by reasoning models."""
    cleaned = re.sub(r"<think>.*?</think>", "", text or "", flags=re.DOTALL)
    return cleaned.strip()


def _extract_json(text: str, fallback: dict[str, Any]) -> dict[str, Any]:
    cleaned = _clean_text(text)
    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if match:
        try:
            data = json.loads(match.group(0))
            if isinstance(data, dict):
                return data
        except json.JSONDecodeError:
            pass
    return fallback


# ---------------------------------------------------------------------------
# Deterministic Python Financial & Stress-Testing Engine (Zero-Hallucination Math)
# ---------------------------------------------------------------------------

_METRIC_PATTERNS: dict[str, list[str]] = {
    "revenue": [
        r"(?:total\s+)?(?:revenue|sales|turnover)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
        r"(?:إجمالي\s+)?(?:الإيرادات|المبيعات)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
    ],
    "cogs": [
        r"(?:cogs|cost\s+of\s+goods\s+sold|cost\s+of\s+sales|purchases)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
        r"(?:تكلفة\s+البضاعة\s+المباعة|تكلفة\s+المبيعات|تكلفة\s+المشتريات)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
    ],
    "opex": [
        r"(?:opex|operating\s+expenses|overhead)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
        r"(?:المصاريف\s+التشغيلية|المصروفات\s+التشغيلية)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
    ],
    "fixed_costs": [
        r"(?:fixed\s+costs?)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
        r"(?:التكاليف\s+الثابتة)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
    ],
    "cash": [
        r"(?:cash(?:\s+and\s+equivalents)?|cash\s+balance)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
        r"(?:النقدية|السيولة\s+النقدية|الرصيد\s+النقدي)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
    ],
    "current_assets": [
        r"(?:current\s+assets)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
        r"(?:الأصول\s+المتداولة)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
    ],
    "current_liabilities": [
        r"(?:current\s+liabilities)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
        r"(?:الالتزامات\s+المتداولة|الخصوم\s+المتداولة)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
    ],
    "inventory": [
        r"(?:inventory|stock)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
        r"(?:المخزون)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
    ],
    "total_debt": [
        r"(?:total\s+debt|total\s+liabilities)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
        r"(?:إجمالي\s+الديون|إجمالي\s+الالتزامات)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
    ],
    "total_equity": [
        r"(?:total\s+equity|shareholders?\s+equity)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
        r"(?:حقوق\s+الملكية)\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)",
    ],
}


def _parse_numeric_inputs(text: str) -> dict[str, float]:
    extracted: dict[str, float] = {}
    for key, patterns in _METRIC_PATTERNS.items():
        for pat in patterns:
            match = re.search(pat, text, flags=re.IGNORECASE)
            if match:
                raw_num = match.group(1).replace(",", "").strip()
                try:
                    extracted[key] = float(raw_num)
                    break
                except ValueError:
                    continue
    return extracted


def _run_deterministic_financial_engine(prompt: str, extra_context: str = "") -> str:
    """Compute exact financial ratios and stress-test scenarios in pure Python."""
    combined = f"{prompt}\n{extra_context}"
    inputs = _parse_numeric_inputs(combined)
    if not inputs:
        return json.dumps(
            {
                "status": "no_structured_numbers_detected",
                "note": "No explicit key-value financial figures detected in text; agents must rely strictly on uploaded workspace files or request missing figures.",
            },
            ensure_ascii=False,
        )

    metrics: dict[str, Any] = {"extracted_inputs": inputs, "computed_ratios": {}, "stress_tests": {}}
    rev = inputs.get("revenue")
    cogs = inputs.get("cogs")
    opex = inputs.get("opex")
    fixed_costs = inputs.get("fixed_costs")
    curr_assets = inputs.get("current_assets")
    curr_liab = inputs.get("current_liabilities")
    inventory = inputs.get("inventory", 0.0)
    debt = inputs.get("total_debt")
    equity = inputs.get("total_equity")

    gross_profit: float | None = None
    if rev is not None and cogs is not None:
        gross_profit = round(rev - cogs, 2)
        metrics["computed_ratios"]["gross_profit"] = gross_profit
        if rev > 0:
            metrics["computed_ratios"]["gross_margin_pct"] = round((gross_profit / rev) * 100, 2)

    ebit: float | None = None
    if gross_profit is not None and opex is not None:
        ebit = round(gross_profit - opex, 2)
        metrics["computed_ratios"]["operating_profit_ebit"] = ebit
        if rev and rev > 0:
            metrics["computed_ratios"]["operating_margin_pct"] = round((ebit / rev) * 100, 2)

    if curr_assets is not None and curr_liab is not None:
        metrics["computed_ratios"]["working_capital"] = round(curr_assets - curr_liab, 2)
        if curr_liab > 0:
            metrics["computed_ratios"]["current_ratio"] = round(curr_assets / curr_liab, 2)
            metrics["computed_ratios"]["quick_ratio"] = round((curr_assets - inventory) / curr_liab, 2)

    if debt is not None and equity is not None and equity > 0:
        metrics["computed_ratios"]["debt_to_equity"] = round(debt / equity, 2)

    if fixed_costs is not None and rev is not None and cogs is not None and rev > 0:
        cm_ratio = (rev - cogs) / rev
        if cm_ratio > 0:
            metrics["computed_ratios"]["break_even_revenue"] = round(fixed_costs / cm_ratio, 2)

    # Mandatory Stress Tests (Scenario Analysis)
    if rev is not None:
        rev_down_20 = round(rev * 0.80, 2)
        scenario_a: dict[str, Any] = {"shocked_revenue_minus_20pct": rev_down_20}
        if cogs is not None:
            # Assume variable COGS scales with revenue
            scaled_cogs = round(cogs * 0.80, 2)
            gp_a = round(rev_down_20 - scaled_cogs, 2)
            scenario_a["projected_gross_profit"] = gp_a
            if opex is not None:
                scenario_a["projected_operating_profit"] = round(gp_a - opex, 2)
        metrics["stress_tests"]["scenario_1_revenue_drop_20pct"] = scenario_a

    if cogs is not None and rev is not None:
        cogs_up_15 = round(cogs * 1.15, 2)
        gp_b = round(rev - cogs_up_15, 2)
        scenario_b: dict[str, Any] = {
            "shocked_cogs_plus_15pct": cogs_up_15,
            "projected_gross_profit": gp_b,
            "projected_gross_margin_pct": round((gp_b / rev) * 100, 2) if rev > 0 else 0.0,
        }
        if opex is not None:
            scenario_b["projected_operating_profit"] = round(gp_b - opex, 2)
        metrics["stress_tests"]["scenario_2_cogs_surge_15pct"] = scenario_b

    return json.dumps(metrics, ensure_ascii=False)


# ---------------------------------------------------------------------------
# External Connectors (Web Search, PostgreSQL Workspaces, Cloudflare R2)
# ---------------------------------------------------------------------------

class _DDGParser(HTMLParser):
    """Lightweight HTML parser for DuckDuckGo search results."""

    def __init__(self) -> None:
        super().__init__()
        self.results: list[dict[str, str]] = []
        self._in_title = False
        self._in_snippet = False
        self._current_title: list[str] = []
        self._current_snippet: list[str] = []
        self._current_url = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        cls = attr_map.get("class") or ""
        if tag == "a" and "result__a" in cls:
            self._in_title = True
            self._current_title = []
            self._current_url = attr_map.get("href") or ""
        elif tag in ("a", "div", "span") and "result__snippet" in cls:
            self._in_snippet = True
            self._current_snippet = []

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._current_title.append(data)
        elif self._in_snippet:
            self._current_snippet.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._in_title:
            self._in_title = False
        elif tag in ("a", "div", "span") and self._in_snippet:
            self._in_snippet = False
            title = "".join(self._current_title).strip()
            snippet = "".join(self._current_snippet).strip()
            if title or snippet:
                self.results.append(
                    {
                        "title": title,
                        "url": self._current_url,
                        "snippet": snippet,
                    }
                )


def _search_web_sync(query: str, max_results: int = 5) -> str:
    """Search the live web using Tavily (if configured) or DuckDuckGo fallback."""
    tavily_key = os.getenv("TAVILY_API_KEY", "").strip()
    if tavily_key:
        try:
            payload = json.dumps(
                {
                    "api_key": tavily_key,
                    "query": query,
                    "search_depth": "basic",
                    "max_results": max_results,
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                "https://api.tavily.com/search",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                body = json.loads(resp.read().decode("utf-8", errors="replace"))
                items = [
                    {
                        "title": r.get("title", ""),
                        "url": r.get("url", ""),
                        "snippet": r.get("content", ""),
                    }
                    for r in body.get("results", [])[:max_results]
                ]
                return json.dumps(items, ensure_ascii=False)
        except Exception:
            pass

    try:
        encoded_q = urllib.parse.urlencode({"q": query}).encode("utf-8")
        req = urllib.request.Request(
            "https://html.duckduckgo.com/html/",
            data=encoded_q,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
                ),
                "Content-Type": "application/x-www-form-urlencoded",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            html_text = resp.read().decode("utf-8", errors="replace")
        parser = _DDGParser()
        parser.feed(html_text)
        if parser.results:
            return json.dumps(parser.results[:max_results], ensure_ascii=False)
        return "No live search results matched the query."
    except Exception as exc:
        return f"Web search error: {exc}"


def _fetch_projects_context() -> str:
    """Fetch active company workspaces / projects from PostgreSQL."""
    db_url = os.getenv("DATABASE_URL", "").strip()
    if not db_url:
        return "Database is not configured."
    try:
        with psycopg.connect(db_url, connect_timeout=5) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM projects LIMIT 25;")
                rows = cur.fetchall()
                cols = [desc[0] for desc in (cur.description or [])]
                items = [dict(zip(cols, row)) for row in rows]
                return json.dumps(items, default=str, ensure_ascii=False)
    except Exception as exc:
        return f"Could not read projects table: {exc}"


def _create_projects_in_db(projects_list: list[dict[str, Any]]) -> str:
    """Create or persist new company workspaces / projects in PostgreSQL."""
    db_url = os.getenv("DATABASE_URL", "").strip()
    if not db_url:
        return "Database is not configured."

    try:
        with psycopg.connect(db_url, connect_timeout=5) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT column_name, column_default, data_type
                    FROM information_schema.columns
                    WHERE table_schema = 'public' AND table_name = 'projects';
                    """
                )
                schema_rows = cur.fetchall()
                if not schema_rows:
                    return "Table 'projects' was not found in PostgreSQL."

                col_info = {
                    row[0]: {"default": row[1], "type": row[2]} for row in schema_rows
                }
                created_records: list[dict[str, Any]] = []

                for proj in projects_list:
                    title_val = str(
                        proj.get("name") or proj.get("title") or "Untitled Workspace"
                    ).strip()
                    desc_val = str(proj.get("description") or "").strip()
                    status_val = str(proj.get("status") or "active").strip()

                    row_data: dict[str, Any] = {}
                    if (
                        "id" in col_info
                        and col_info["id"]["default"] is None
                        and "uuid" in col_info["id"]["type"].lower()
                    ):
                        row_data["id"] = str(uuid.uuid4())

                    if "name" in col_info:
                        row_data["name"] = title_val
                    elif "title" in col_info:
                        row_data["title"] = title_val

                    for desc_col in ("description", "details", "summary", "content"):
                        if desc_col in col_info:
                            row_data[desc_col] = desc_val
                            break

                    if "status" in col_info:
                        row_data["status"] = status_val

                    if not row_data:
                        return f"No compatible columns found in projects table: {list(col_info.keys())}"

                    cols_sql = ", ".join(row_data.keys())
                    placeholders = ", ".join(["%s"] * len(row_data))
                    cur.execute(
                        f"INSERT INTO projects ({cols_sql}) VALUES ({placeholders}) RETURNING *;",
                        list(row_data.values()),
                    )
                    inserted = cur.fetchone()
                    ret_cols = [d[0] for d in (cur.description or [])]
                    if inserted:
                        created_records.append(dict(zip(ret_cols, inserted)))

            conn.commit()
        return json.dumps(created_records, default=str, ensure_ascii=False)
    except Exception as exc:
        return f"Failed to insert project into PostgreSQL: {exc}"


def _fetch_files_context() -> str:
    """List workspace files stored in Cloudflare R2 active memory."""
    access_key = os.getenv("R2_ACCESS_KEY_ID", "").strip()
    secret_key = os.getenv("R2_SECRET_ACCESS_KEY", "").strip()
    bucket_name = os.getenv("R2_BUCKET_NAME", "").strip()
    endpoint_url = os.getenv("R2_ENDPOINT_URL", "").strip()
    if not all([access_key, secret_key, bucket_name, endpoint_url]):
        return "Object storage is not configured."

    region_name = "us-east-1"
    host = endpoint_url.replace("https://", "").replace("http://", "").split("/")[0]
    parts = host.split(".")
    if len(parts) >= 3 and parts[0] == "s3":
        region_name = parts[1]

    try:
        client = boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            region_name=region_name,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": "path"},
            ),
        )
        resp = client.list_objects_v2(Bucket=bucket_name, MaxKeys=50)
        files = [
            {
                "key": item["Key"],
                "size_bytes": item["Size"],
                "last_modified": item["LastModified"].isoformat(),
            }
            for item in resp.get("Contents", [])
        ]
        return json.dumps(files, ensure_ascii=False)
    except Exception as exc:
        return f"Could not list files: {exc}"


# ---------------------------------------------------------------------------
# R.A.M.I Multi-Agent Orchestrator
# ---------------------------------------------------------------------------

class JarvisOrchestrator:
    """
    R.A.M.I Consulting & Intelligence Orchestrator:
      - Core Orchestrator & Verification Gate: Groq (low-latency routing & audit)
      - Data Intelligence & Financial Consultant: Google AI Studio (Gemini)
      - Operations Consultant: Groq fast analytical worker
      - Business Strategy & Risk/Compliance: OpenRouter deep reasoning
      - Executive Consultant: Lead Strategist synthesis & conflict resolution
    """

    def __init__(self) -> None:
        shared_groq_key = (
            os.getenv("AI_API_KEY", "").strip()
            or os.getenv("GROQ_API_KEY", "").strip()
        )
        gemini_key = (
            os.getenv("RAMI_RESEARCH_API_KEY", "").strip()
            or os.getenv("GEMINI_API_KEY", "").strip()
        )
        strategist_key = (
            os.getenv("RAMI_STRATEGIST_API_KEY", "").strip()
            or shared_groq_key
        )
        coder_key = (
            os.getenv("RAMI_CODER_API_KEY", "").strip()
            or shared_groq_key
        )
        critic_key = (
            os.getenv("RAMI_CRITIC_API_KEY", "").strip()
            or os.getenv("OPENROUTER_API_KEY", "").strip()
        )

        self.endpoints: dict[str, AgentEndpoint] = {}

        # Google AI Studio: Data Intelligence & Financial Analysis (long context)
        if gemini_key:
            self.endpoints["research"] = AgentEndpoint(
                role="research",
                provider="google",
                model=os.getenv("RAMI_RESEARCH_MODEL", "").strip() or "gemini-3.8-flash",
                base_url=os.getenv("RAMI_RESEARCH_BASE_URL", "").strip()
                or "https://generativelanguage.googleapis.com/v1beta/openai/",
                api_key=gemini_key,
            )

        # Groq Worker 1: Orchestrator Core & Executive Synthesis
        if strategist_key:
            self.endpoints["strategist"] = AgentEndpoint(
                role="strategist",
                provider="groq",
                model=os.getenv("RAMI_STRATEGIST_MODEL", "").strip()
                or os.getenv("ORCHESTRATOR_MODEL", "").strip()
                or "openai/gpt-oss-120b",
                base_url=os.getenv("RAMI_STRATEGIST_BASE_URL", "").strip()
                or os.getenv("AI_BASE_URL", "").strip()
                or DEFAULT_BASE_URL,
                api_key=strategist_key,
            )

        # Groq Worker 2: Operations Consultant, Code & Fast Verification
        if coder_key:
            self.endpoints["coder"] = AgentEndpoint(
                role="coder",
                provider="groq",
                model=os.getenv("RAMI_CODER_MODEL", "").strip()
                or os.getenv("AI_MODEL", "").strip()
                or DEFAULT_WORKER_MODEL,
                base_url=os.getenv("RAMI_CODER_BASE_URL", "").strip()
                or os.getenv("AI_BASE_URL", "").strip()
                or DEFAULT_BASE_URL,
                api_key=coder_key,
            )

        # OpenRouter: Strategy, Risk & Compliance, and Independent Verification
        if critic_key:
            self.endpoints["critic"] = AgentEndpoint(
                role="critic",
                provider="openrouter",
                model=os.getenv("RAMI_CRITIC_MODEL", "").strip() or "openrouter/free",
                base_url=os.getenv("RAMI_CRITIC_BASE_URL", "").strip()
                or "https://openrouter.ai/api/v1",
                api_key=critic_key,
            )

        if not self.endpoints:
            raise ValueError("No AI provider API keys are configured.")

        self._clients: dict[tuple[str, str], AsyncOpenAI] = {}
        primary_orch = self.endpoints.get("strategist") or next(iter(self.endpoints.values()))
        primary_work = self.endpoints.get("coder") or primary_orch
        self.orchestrator_model = primary_orch.model
        self.worker_model = primary_work.model

    def _get_client(self, ep: AgentEndpoint) -> AsyncOpenAI:
        cache_key = (ep.base_url, ep.api_key)
        if cache_key not in self._clients:
            headers = None
            if "openrouter.ai" in ep.base_url:
                headers = {
                    "HTTP-Referer": "https://jarvis-ai-sepia-nine.vercel.app",
                    "X-Title": "RAMI Consulting Intelligence",
                }
            self._clients[cache_key] = AsyncOpenAI(
                api_key=ep.api_key,
                base_url=ep.base_url,
                default_headers=headers,
                timeout=22.0,
            )
        return self._clients[cache_key]

    def _build_failover_chain(self, preferred_role: str) -> list[AgentEndpoint]:
        order = [preferred_role, "strategist", "coder", "research", "critic"]
        chain: list[AgentEndpoint] = []
        seen: set[tuple[str, str, str]] = set()

        for role in order:
            ep = self.endpoints.get(role)
            if ep:
                sig = (ep.base_url, ep.model, ep.api_key)
                if sig not in seen:
                    seen.add(sig)
                    chain.append(ep)

        groq_ep = self.endpoints.get("strategist") or self.endpoints.get("coder")
        if groq_ep and "api.groq.com" in groq_ep.base_url:
            backup = AgentEndpoint(
                role="groq_backup",
                provider="groq",
                model="openai/gpt-oss-20b",
                base_url=groq_ep.base_url,
                api_key=groq_ep.api_key,
            )
            sig = (backup.base_url, backup.model, backup.api_key)
            if sig not in seen:
                chain.append(backup)

        return chain

    async def _call_agent(
        self,
        preferred_role: str,
        messages: list[dict[str, str]],
        temperature: float = 0.25,
    ) -> tuple[str, AgentEndpoint]:
        chain = self._build_failover_chain(preferred_role)
        last_exc: Exception | None = None

        for ep in chain:
            client = self._get_client(ep)
            try:
                completion = await client.chat.completions.create(
                    model=ep.model,
                    messages=messages,
                    temperature=temperature,
                )
                raw = completion.choices[0].message.content if completion.choices else ""
                cleaned = _clean_text(raw or "")
                if cleaned:
                    return cleaned, ep
            except OpenAIError as exc:
                last_exc = exc
                continue
            except Exception as exc:
                last_exc = exc
                continue

        if last_exc is not None:
            raise last_exc
        return "", chain[0]

    async def _plan(
        self, prompt: str, history: list[dict[str, str]], workspace_summary: str
    ) -> list[dict[str, str]]:
        planner_system = (
            "You are the R.A.M.I Core Orchestrator — a multi-agent Financial & Business Intelligence Consulting Manager. "
            "Analyze the client's request and decompose it into 1 to 5 focused tasks assigned to specialist agents:\n"
            "=== CONSULTING SPECIALISTS ===\n"
            "- 'data_agent': inspects CSV/Excel/PDF/R2 datasets, detects missing values, anomalies, and enforces Data Quality Check.\n"
            "- 'financial_agent': analyzes Income Statement, Balance Sheet, Cash Flow, profit margins, liquidity/debt ratios, working capital, break-even, budget variance, and 3/6/12-month forecasts using deterministic Python outputs.\n"
            "- 'operations_agent': investigates operational efficiency, expense spikes, cost reduction, resource allocation, productivity, and operational KPIs.\n"
            "- 'strategy_agent': evaluates business model, pricing strategy, market positioning, growth opportunities, customer retention, and investment scenarios.\n"
            "- 'risk_agent': independently audits liquidity, credit, operational, market, inventory, and revenue concentration risks, and runs stress tests.\n"
            "=== PLATFORM & UTILITY WORKERS ===\n"
            "- 'web_search': searches live market/competitor news or external facts.\n"
            "- 'coder': builds scripts, HTML/CSS dashboards, or [FILE:filename.ext]...[/FILE] deliverables.\n"
            "- 'projects': reads existing company workspaces/projects from PostgreSQL.\n"
            "- 'project_creator': creates and persists a new company workspace/project in PostgreSQL.\n"
            "- 'files': inspects client files stored in Cloudflare R2.\n\n"
            "ROUTING RULES:\n"
            "1. For business/financial diagnostics (e.g., profit drop, financial review, company analysis), include 'data_agent', 'financial_agent', 'operations_agent', 'strategy_agent', and 'risk_agent'.\n"
            "2. For non-consulting tasks (pure coding, web search, workspace CRUD), select only the relevant utility agents.\n\n"
            "Return ONLY valid JSON:\n"
            '{"tasks": [{"agent": "data_agent|financial_agent|operations_agent|strategy_agent|risk_agent|web_search|coder|projects|project_creator|files", "instruction": "clear, concrete subtask"}]}'
        )
        messages = [{"role": "system", "content": planner_system}]
        messages.extend(history[-6:])
        messages.append(
            {
                "role": "user",
                "content": f"Active Workspace Context:\n{workspace_summary}\n\nClient Request:\n{prompt}",
            }
        )

        raw, _ = await self._call_agent("strategist", messages, temperature=0.1)
        parsed = _extract_json(
            raw,
            {"tasks": [{"agent": "financial_agent", "instruction": prompt}]},
        )
        tasks = parsed.get("tasks", [])[:5]
        valid_agents = {
            "data_agent",
            "financial_agent",
            "operations_agent",
            "strategy_agent",
            "risk_agent",
            "web_search",
            "coder",
            "projects",
            "project_creator",
            "files",
        }
        cleaned_tasks: list[dict[str, str]] = []
        for t in tasks:
            if not isinstance(t, dict) or not t.get("instruction"):
                continue
            agent_name = str(t.get("agent", "financial_agent")).lower().strip()
            if agent_name not in valid_agents:
                agent_name = "financial_agent"
            cleaned_tasks.append(
                {
                    "agent": agent_name,
                    "instruction": str(t["instruction"]).strip(),
                }
            )
        return cleaned_tasks or [{"agent": "financial_agent", "instruction": prompt}]

    async def _run_project_creator(
        self,
        instruction: str,
        original_prompt: str,
        prior_context: str,
    ) -> dict[str, str]:
        extractor_system = (
            "You are the Workspace & Project Creator Agent for R.A.M.I. "
            "Extract the company workspace(s) or project(s) to create from the request. "
            "Return ONLY valid JSON:\n"
            '{"projects": [{"name": "Company / Workspace Title", "description": "Industry, financial scope, and objectives", "status": "active"}]}'
        )
        user_msg = (
            f"Original Request: {original_prompt}\n"
            f"Task Instruction: {instruction}\n"
        )
        if prior_context:
            user_msg += f"\nContext from earlier agents:\n{prior_context}"

        raw, used_ep = await self._call_agent(
            "strategist",
            [
                {"role": "system", "content": extractor_system},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.2,
        )
        parsed = _extract_json(
            raw,
            {
                "projects": [
                    {
                        "name": instruction[:80],
                        "description": original_prompt,
                        "status": "active",
                    }
                ]
            },
        )
        projects_to_create = parsed.get("projects")
        if not isinstance(projects_to_create, list) or not projects_to_create:
            projects_to_create = [
                {
                    "name": instruction[:80],
                    "description": original_prompt,
                    "status": "active",
                }
            ]

        db_result = await asyncio.to_thread(
            _create_projects_in_db, projects_to_create[:5]
        )
        return {
            "agent": "project_creator",
            "model": used_ep.model,
            "instruction": instruction,
            "output": f"Workspace database insert result:\n{db_result}",
        }

    async def _run_worker(
        self,
        task: dict[str, str],
        original_prompt: str,
        shared_context: dict[str, str],
        prior_context: str = "",
    ) -> dict[str, str]:
        agent = task["agent"]
        instruction = task["instruction"]
        python_math = shared_context.get("python_math", "{}")
        files_ctx = shared_context.get("files", "[]")
        projects_ctx = shared_context.get("projects", "[]")

        if agent == "project_creator":
            return await self._run_project_creator(
                instruction, original_prompt, prior_context
            )

        if agent == "data_agent":
            preferred_role = "research"
            system_prompt = (
                "You are the DATA INTELLIGENCE AGENT (Quality Gate 1) for R.A.M.I.\n"
                "Responsibilities:\n"
                "1. Inspect available workspace records, R2 files, and user-provided figures.\n"
                "2. Validate data completeness, detect missing values, duplicates, or anomalies.\n"
                "3. STRICT RULE: Never allow downstream agents to draw unverified conclusions on incomplete data without listing explicit Data Quality Caveats and missing data items needed.\n"
                f"WORKSPACE_PROJECTS_JSON:\n{projects_ctx}\n"
                f"CLOUDFLARE_R2_FILES_JSON:\n{files_ctx}\n"
                f"PYTHON_EXTRACTED_METRICS_JSON:\n{python_math}"
            )
        elif agent == "financial_agent":
            preferred_role = "research"
            system_prompt = (
                "You are the FINANCIAL CONSULTANT AGENT for R.A.M.I.\n"
                "Responsibilities:\n"
                "1. Analyze Income Statement, Balance Sheet, Cash Flow, Profit Margins, Liquidity & Debt Ratios, Working Capital, Break-even, Cost Structure, and Budget Variance.\n"
                "2. Build 3, 6, and 12-month financial projections with explicit assumptions.\n"
                "3. STRICT ENGINEERING RULE: Never guess arithmetic. Rely strictly on the deterministic Python calculations below and clearly flag any missing figures.\n"
                f"DETERMINISTIC_PYTHON_CALCULATIONS_JSON:\n{python_math}\n"
                f"DATA_QUALITY_CONTEXT:\n{prior_context or 'No prior data warnings.'}"
            )
        elif agent == "operations_agent":
            preferred_role = "coder"
            system_prompt = (
                "You are the OPERATIONS CONSULTANT AGENT for R.A.M.I.\n"
                "Responsibilities:\n"
                "1. Diagnose operational efficiency, root causes of rising expenses, resource allocation gaps, and workflow bottlenecks.\n"
                "2. Propose concrete cost-reduction levers, productivity improvements, and operational KPIs.\n"
                f"DETERMINISTIC_PYTHON_CALCULATIONS_JSON:\n{python_math}\n"
                f"DATA_QUALITY_CONTEXT:\n{prior_context or 'No prior data warnings.'}"
            )
        elif agent == "strategy_agent":
            preferred_role = "critic"
            system_prompt = (
                "You are the BUSINESS STRATEGY AGENT for R.A.M.I.\n"
                "Core Question: 'How can this company become significantly more profitable and efficient?'\n"
                "Responsibilities:\n"
                "1. Evaluate Business Model, Pricing Strategy, Market Positioning, Competitive Advantage, Growth Opportunities, Customer Retention, and Revenue Optimization.\n"
                "2. Compare investment/growth scenarios with expected ROI and trade-offs.\n"
                f"WORKSPACE_CONTEXT:\n{projects_ctx}\n"
                f"DETERMINISTIC_PYTHON_CALCULATIONS_JSON:\n{python_math}"
            )
        elif agent == "risk_agent":
            preferred_role = "critic"
            system_prompt = (
                "You are the INDEPENDENT RISK & COMPLIANCE AGENT for R.A.M.I.\n"
                "STRICT RULE: Evaluate risks independently; do NOT blindly agree with optimistic projections.\n"
                "Responsibilities:\n"
                "1. Audit Liquidity Risk, Credit Risk, Operational Risk, Market Risk, Inventory Risk, Revenue Concentration, Cash Flow fragility, and Regulatory/Compliance exposure.\n"
                "2. Interpret the deterministic Stress Tests (-20% revenue drop, +15% COGS spike) and identify breaking points.\n"
                f"DETERMINISTIC_STRESS_TESTS_JSON:\n{python_math}\n"
                f"DATA_QUALITY_CONTEXT:\n{prior_context or 'No prior data warnings.'}"
            )
        elif agent == "web_search":
            search_query, _ = await self._call_agent(
                "research",
                [
                    {
                        "role": "system",
                        "content": (
                            "Convert the instruction into a concise, high-signal web search query "
                            "(3 to 8 words, no quotes or commentary)."
                        ),
                    },
                    {"role": "user", "content": instruction},
                ],
                temperature=0.0,
            )
            search_query = search_query or instruction
            search_results = await asyncio.to_thread(_search_web_sync, search_query)
            preferred_role = "research"
            system_prompt = (
                "You are the Live Market & Web Research Specialist Agent for R.A.M.I. "
                "Synthesize accurate, factual findings from the live search results below and include key source URLs.\n"
                f"SEARCH_QUERY: {search_query}\n"
                f"LIVE_WEB_RESULTS_JSON:\n{search_results}"
            )
        elif agent == "coder":
            preferred_role = "coder"
            system_prompt = (
                "You are the Principal Code & Financial Deliverable Engineering Agent for R.A.M.I. "
                "Write clean, production-ready code, SQL/Python scripts, HTML/CSS dashboards, or structured reports. "
                "If a file is requested, include the complete [FILE:exact_filename.ext]...[/FILE] block."
            )
        elif agent == "projects":
            preferred_role = "strategist"
            system_prompt = (
                "You are the Company Workspaces Specialist Agent for R.A.M.I. "
                "Use the live PostgreSQL workspaces/projects data below to answer accurately.\n"
                f"LIVE_WORKSPACES_JSON:\n{projects_ctx}"
            )
        elif agent == "files":
            preferred_role = "strategist"
            system_prompt = (
                "You are the Cloud Storage Specialist Agent for R.A.M.I. "
                "Use the live Cloudflare R2 file listing below to answer accurately.\n"
                f"LIVE_R2_FILES_JSON:\n{files_ctx}"
            )
        else:
            agent = "financial_agent"
            preferred_role = "strategist"
            system_prompt = (
                "You are the Lead Consulting Analyst for R.A.M.I. "
                "Provide a structured, evidence-based analysis."
            )

        user_payload = (
            f"Original client request: {original_prompt}\n"
            f"Your specific assignment: {instruction}"
        )
        if prior_context and agent not in ("data_agent", "financial_agent", "operations_agent", "risk_agent"):
            user_payload += f"\n\nData Intelligence & Context:\n{prior_context}"

        output_text, used_ep = await self._call_agent(
            preferred_role,
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_payload},
            ],
            temperature=0.25,
        )
        return {
            "agent": agent,
            "model": used_ep.model,
            "instruction": instruction,
            "output": output_text,
        }

    async def _verify_and_synthesize(
        self,
        prompt: str,
        history: list[dict[str, str]],
        worker_results: list[dict[str, str]],
        python_math: str,
    ) -> tuple[str, str, dict[str, str] | None]:
        # Preserve any [FILE:...] blocks produced by workers so they are never lost
        preserved_files: list[str] = []
        for res in worker_results:
            for match in _FILE_TAG_RE.findall(res.get("output", "")):
                if match not in preserved_files:
                    preserved_files.append(match)

        is_consulting_run = any(
            r["agent"] in ("data_agent", "financial_agent", "operations_agent", "strategy_agent", "risk_agent")
            for r in worker_results
        )

        if len(worker_results) == 1 and not is_consulting_run and worker_results[0]["agent"] != "project_creator":
            return (
                worker_results[0]["output"],
                worker_results[0].get("model", self.orchestrator_model),
                None,
            )

        compiled = "\n\n".join(
            f"[{res['agent'].upper()} | {res.get('model', '')}]\n"
            f"Assignment: {res['instruction']}\nFindings:\n{res['output']}"
            for res in worker_results
        )

        # Quality Gate 2: Independent Verification Agent / Layer
        verification_step: dict[str, str] | None = None
        verification_note = ""
        if is_consulting_run or len(worker_results) >= 2:
            try:
                verifier_role = "coder" if "coder" in self.endpoints else "critic"
                verify_text, verify_ep = await self._call_agent(
                    verifier_role,
                    [
                        {
                            "role": "system",
                            "content": (
                                "You are the VERIFICATION AGENT (Quality Gate 2) for R.A.M.I. "
                                "Audit all specialist findings against the deterministic Python calculations and client data. "
                                "In 3-5 concise bullet points, verify: (1) numerical accuracy, (2) unsupported assumptions, "
                                "(3) contradictions between agents, and (4) missing data caveats."
                            ),
                        },
                        {
                            "role": "user",
                            "content": (
                                f"Client Request:\n{prompt}\n\n"
                                f"Deterministic Python Calculations:\n{python_math}\n\n"
                                f"Specialist Outputs:\n{compiled}"
                            ),
                        },
                    ],
                    temperature=0.1,
                )
                if verify_text:
                    verification_note = f"\n\n[VERIFICATION QUALITY GATE | {verify_ep.model}]\n{verify_text}"
                    verification_step = {
                        "agent": "verification_agent",
                        "model": verify_ep.model,
                        "instruction": "Audit numbers, assumptions, and cross-agent consistency",
                        "output": verify_text,
                    }
            except Exception:
                verification_note = ""

        # Executive Consultant Agent: Final Decision, Conflict Resolution & Prioritized Action Plan
        exec_system = (
            "You are the EXECUTIVE CONSULTANT AGENT (Senior Managing Partner) of R.A.M.I.\n"
            "Synthesize the specialist team's outputs and the Verification Quality Gate audit into a single, authoritative "
            "Executive Consulting Report in the EXACT SAME LANGUAGE as the user's request.\n"
            "Your synthesis must:\n"
            "1. Present an Executive Summary & Core Diagnosis.\n"
            "2. Integrate verified financial metrics, operational root causes, strategic options, and stress-test risks.\n"
            "3. Resolve any conflicting recommendations between specialists.\n"
            "4. Deliver a Prioritized Action Plan ranked by Impact, Cost, and Risk, plus Monthly Follow-up KPIs.\n"
            "5. Explicitly state any Data Quality Caveats or missing data needed from the client.\n"
            "6. If any worker produced a [FILE:filename.ext]...[/FILE] block, preserve it verbatim."
        )
        messages = [{"role": "system", "content": exec_system}]
        messages.extend(history[-4:])
        messages.append(
            {
                "role": "user",
                "content": f"Client Request:\n{prompt}\n\nTeam Findings:\n{compiled}{verification_note}",
            }
        )

        final_text, exec_ep = await self._call_agent("strategist", messages, temperature=0.25)

        for file_block in preserved_files:
            if "[FILE:" not in final_text:
                final_text = f"{final_text}\n\n{file_block}".strip()

        return final_text, exec_ep.model, verification_step

    async def run(self, prompt: str, history: list[dict[str, str]]) -> dict[str, Any]:
        # Wave 0: Fetch Workspace Context (PostgreSQL + R2) & run Deterministic Python Engine concurrently
        projects_ctx, files_ctx = await asyncio.gather(
            asyncio.to_thread(_fetch_projects_context),
            asyncio.to_thread(_fetch_files_context),
        )
        python_math = _run_deterministic_financial_engine(prompt, f"{projects_ctx}\n{files_ctx}")
        shared_context = {
            "projects": projects_ctx,
            "files": files_ctx,
            "python_math": python_math,
        }
        workspace_summary = f"Projects/Workspaces: {projects_ctx[:1200]}\nR2 Files: {files_ctx[:1200]}"

        tasks = await self._plan(prompt, history, workspace_summary)

        # Wave 1: Data Intelligence Agent (Quality Gate 1) runs first if selected
        data_tasks = [t for t in tasks if t["agent"] == "data_agent"]
        data_results: list[dict[str, str]] = []
        if data_tasks:
            data_results = list(
                await asyncio.gather(
                    *(self._run_worker(task, prompt, shared_context) for task in data_tasks)
                )
            )
        data_caveats = "\n\n".join(r["output"] for r in data_results)

        # Wave 2: Parallel Specialist Execution (Financial, Operations, Strategy, Risk, Web, Coder, Files)
        wave2_tasks = [
            t for t in tasks if t["agent"] not in ("data_agent", "project_creator")
        ]
        wave2_results: list[dict[str, str]] = []
        if wave2_tasks:
            wave2_results = list(
                await asyncio.gather(
                    *(
                        self._run_worker(task, prompt, shared_context, data_caveats)
                        for task in wave2_tasks
                    )
                )
            )

        # Wave 3: Workspace/Project Persistence if requested
        wave3_tasks = [t for t in tasks if t["agent"] == "project_creator"]
        wave3_results: list[dict[str, str]] = []
        if wave3_tasks:
            prior_all = "\n\n".join(
                f"[{r['agent'].upper()}]: {r['output']}" for r in (data_results + wave2_results)
            )
            wave3_results = list(
                await asyncio.gather(
                    *(
                        self._run_worker(task, prompt, shared_context, prior_all)
                        for task in wave3_tasks
                    )
                )
            )

        all_results = data_results + wave2_results + wave3_results

        # Wave 4: Verification Quality Gate 2 + Executive Consultant Synthesis
        final_reply, exec_model, verification_step = await self._verify_and_synthesize(
            prompt, history, all_results, python_math
        )
        if verification_step:
            all_results.append(verification_step)

        agents_used = [w["agent"] for w in all_results] + ["executive_agent"]
        return {
            "reply": final_reply,
            "orchestrator_model": exec_model,
            "worker_model": self.worker_model,
            "agents_used": agents_used,
            "steps": all_results,
        }
