"""R.A.M.I Multi-Agent Financial & Business Intelligence Consulting Orchestrator."""
import asyncio
from dataclasses import dataclass
from html.parser import HTMLParser
import json
import os
import re
from typing import Any
import urllib.parse
import urllib.request

from openai import AsyncOpenAI, OpenAIError

from app.database.connection import (
    append_workspace_message,
    fetch_workspace_history,
    list_all_workspaces,
    save_workspace_report,
)
from app.storage.cloud_storage import load_workspace_vault
from services.financial_engine import get_sector_playbook, run_financial_analysis

DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_WORKER_MODEL = "qwen/qwen3.8-27b"

_FILE_TAG_RE = re.compile(
    r"\[FILE:\s*([^\]]+?)\s*\](.*?)\[/FILE\]",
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


def extract_file_deliverables(text: str) -> list[dict[str, str]]:
    files: list[dict[str, str]] = []
    for match in _FILE_TAG_RE.finditer(text or ""):
        fname = match.group(1).strip()
        content = match.group(2).strip()
        if fname and content:
            files.append({"filename": fname, "content": content})
    return files


class _DDGParser(HTMLParser):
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
                    {"title": title, "url": self._current_url, "snippet": snippet}
                )


def _search_web_sync(query: str, max_results: int = 5) -> str:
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


class JarvisOrchestrator:
    """
    R.A.M.I Multi-Agent Consulting Orchestrator:
      - Core Orchestrator & Executive Synthesis: Groq (strategist)
      - Operations Consultant & Verification Gate: Groq (coder)
      - Data Intelligence & Financial Consultant: Google AI Studio / Gemini (research)
      - Business Strategy (Iraq + Global Solutions) & Risk/Compliance: OpenRouter (critic)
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

        if gemini_key:
            self.endpoints["research"] = AgentEndpoint(
                role="research",
                provider="google",
                model=os.getenv("RAMI_RESEARCH_MODEL", "").strip() or "gemini-2.5-flash",
                base_url=os.getenv("RAMI_RESEARCH_BASE_URL", "").strip()
                or "https://generativelanguage.googleapis.com/v1beta/openai/",
                api_key=gemini_key,
            )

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
        self,
        prompt: str,
        history: list[dict[str, str]],
        workspace_profile: dict[str, Any] | None,
        has_manifests: bool,
    ) -> list[dict[str, str]]:
        # Inside a Company Workspace, always run the full 5-specialist consulting squad
        if workspace_profile is not None:
            company_name = workspace_profile.get("name", "الشركة")
            industry = workspace_profile.get("industry", "general")
            location = workspace_profile.get("location", "العراق")
            return [
                {
                    "agent": "data_agent",
                    "instruction": f"Audit uploaded datasets and data completeness for {company_name}.",
                },
                {
                    "agent": "financial_agent",
                    "instruction": f"Analyze financial ratios, margins, liquidity, forecasts, and MoM changes for {company_name}.",
                },
                {
                    "agent": "operations_agent",
                    "instruction": f"Identify operational bottlenecks, expense spikes, and efficiency KPIs for {company_name}.",
                },
                {
                    "agent": "strategy_agent",
                    "instruction": f"Design 30-day & 90-day practical business solutions tailored to {industry} in {location} and global benchmarks.",
                },
                {
                    "agent": "risk_agent",
                    "instruction": f"Independently audit financial, operational, market, and stress-test risks for {company_name}.",
                },
            ]

        planner_system = (
            "You are the R.A.M.I Core Orchestrator. Classify the user's request into 1 to 5 specialist tasks:\n"
            "- 'data_agent': inspects datasets/files and enforces Data Quality Check.\n"
            "- 'financial_agent': analyzes financial ratios, profitability, cash flow, break-even, and forecasts.\n"
            "- 'operations_agent': investigates operational efficiency, expense spikes, and KPIs.\n"
            "- 'strategy_agent': proposes actionable 30/90-day business solutions grounded in Iraqi & global market playbooks.\n"
            "- 'risk_agent': audits liquidity, credit, inventory, and stress-test risks.\n"
            "- 'web_search': searches live internet for market facts, prices, or news.\n"
            "- 'coder': writes scripts, dashboards, or [FILE:filename.ext]...[/FILE] deliverables.\n"
            "- 'workspaces': lists active company workspaces in PostgreSQL.\n\n"
            "If the prompt asks for business/financial analysis, advice, or diagnosing a commercial activity, "
            "assign the full consulting team ('data_agent', 'financial_agent', 'operations_agent', 'strategy_agent', 'risk_agent').\n"
            "Return ONLY valid JSON:\n"
            '{"tasks": [{"agent": "data_agent|financial_agent|operations_agent|strategy_agent|risk_agent|web_search|coder|workspaces", "instruction": "specific task"}]}'
        )
        messages = [{"role": "system", "content": planner_system}]
        messages.extend(history[-6:])
        messages.append(
            {
                "role": "user",
                "content": f"Uploaded Data Available: {has_manifests}\nUser Request:\n{prompt}",
            }
        )

        raw, _ = await self._call_agent("strategist", messages, temperature=0.1)
        parsed = _extract_json(
            raw,
            {"tasks": [{"agent": "strategy_agent", "instruction": prompt}]},
        )
        valid_agents = {
            "data_agent",
            "financial_agent",
            "operations_agent",
            "strategy_agent",
            "risk_agent",
            "web_search",
            "coder",
            "workspaces",
        }
        cleaned: list[dict[str, str]] = []
        for t in parsed.get("tasks", [])[:5]:
            if not isinstance(t, dict) or not t.get("instruction"):
                continue
            ag = str(t.get("agent", "strategy_agent")).lower().strip()
            if ag not in valid_agents:
                ag = "strategy_agent"
            cleaned.append({"agent": ag, "instruction": str(t["instruction"]).strip()})
        return cleaned or [{"agent": "strategy_agent", "instruction": prompt}]

    async def _run_worker(
        self,
        task: dict[str, str],
        original_prompt: str,
        context_bundle: dict[str, Any],
        data_caveats: str = "",
    ) -> dict[str, str]:
        agent = task["agent"]
        instruction = task["instruction"]

        ws_profile = context_bundle.get("workspace_profile") or {}
        playbook = context_bundle.get("sector_playbook") or get_sector_playbook("general")
        python_math = json.dumps(context_bundle.get("computed_metrics") or {}, ensure_ascii=False)
        vault_summary = json.dumps(context_bundle.get("vault_summary") or {}, ensure_ascii=False)
        prior_reports_summary = json.dumps(
            context_bundle.get("prior_reports_summary") or [], ensure_ascii=False
        )

        company_header = (
            f"Company: {ws_profile.get('name', 'General Inquiry')} | "
            f"Sector: {playbook.get('sector_name_ar')} ({playbook.get('sector_code')}) | "
            f"Market/Location: {ws_profile.get('location', 'العراق')} | "
            f"Currency: {ws_profile.get('currency', 'IQD')}"
        )

        if agent == "data_agent":
            preferred_role = "research"
            system_prompt = (
                "You are the DATA INTELLIGENCE AGENT (Quality Gate 1) for R.A.M.I.\n"
                f"{company_header}\n"
                "Responsibilities:\n"
                "1. Inspect uploaded datasets, column totals, sample rows, and extracted financial figures.\n"
                "2. Flag missing cells, duplicate rows, negative anomalies, or absent core financial statements.\n"
                "3. Enforce Data Quality Caveats so downstream agents never treat incomplete data as complete.\n"
                f"WORKSPACE_VAULT_JSON:\n{vault_summary[:6500]}\n"
                f"PYTHON_EXTRACTED_INPUTS_JSON:\n{python_math[:3500]}"
            )
        elif agent == "financial_agent":
            preferred_role = "research"
            system_prompt = (
                "You are the FINANCIAL CONSULTANT AGENT for R.A.M.I.\n"
                f"{company_header}\n"
                "Responsibilities:\n"
                "1. Analyze profitability margins, liquidity ratios, working capital, break-even, debt ratios, 3/6/12-month forecasts, and historical period-over-period changes.\n"
                "2. STRICT RULE: Never invent arithmetic. Use ONLY the deterministic Python calculations below.\n"
                f"DETERMINISTIC_PYTHON_FINANCIAL_JSON:\n{python_math[:5500]}\n"
                f"PRIOR_REPORTS_HISTORY:\n{prior_reports_summary[:2500]}\n"
                f"DATA_QUALITY_GATE_1:\n{data_caveats}"
            )
        elif agent == "operations_agent":
            preferred_role = "coder"
            system_prompt = (
                "You are the OPERATIONS CONSULTANT AGENT for R.A.M.I.\n"
                f"{company_header}\n"
                "Responsibilities:\n"
                "1. Diagnose root causes of rising operating expenses, inventory turnover delays, shrinkage/waste, and staffing/workflow inefficiencies.\n"
                "2. Define concrete operational KPIs tailored to this business.\n"
                f"SECTOR_CORE_KPIS: {json.dumps(playbook.get('core_kpis', []), ensure_ascii=False)}\n"
                f"DETERMINISTIC_PYTHON_FINANCIAL_JSON:\n{python_math[:4500]}\n"
                f"DATA_QUALITY_GATE_1:\n{data_caveats}"
            )
        elif agent == "strategy_agent":
            preferred_role = "critic"
            system_prompt = (
                "You are the BUSINESS STRATEGY & MARKET SOLUTIONS AGENT for R.A.M.I.\n"
                f"{company_header}\n"
                "CORE MISSION: Do NOT stop at diagnosing numbers. Deliver concrete, practical, revenue-boosting and cost-saving BUSINESS SOLUTIONS "
                "grounded in REAL LOCAL IRAQI MARKET DYNAMICS and PROVEN GLOBAL BENCHMARKS for this exact industry.\n"
                "Structure your solutions into:\n"
                "- **حلول سريعة التنفيذ (خلال 30 يوماً / Quick Wins)**: low-cost, immediate impact actions.\n"
                "- **حلول هيكلية ونمو (خلال 90 يوماً / Strategic Moves)**: pricing, product mix, supply chain, digital payments (ZainCash/QiCard), and customer retention.\n"
                "For each solution specify: Action Steps, Estimated Cost, and Expected ROI/Impact.\n"
                f"IRAQ_LOCAL_SECTOR_PLAYBOOK:\n{json.dumps(playbook, ensure_ascii=False)}\n"
                f"DETERMINISTIC_PYTHON_FINANCIAL_JSON:\n{python_math[:4000]}"
            )
        elif agent == "risk_agent":
            preferred_role = "critic"
            system_prompt = (
                "You are the INDEPENDENT RISK & COMPLIANCE AGENT for R.A.M.I.\n"
                f"{company_header}\n"
                "STRICT RULE: Evaluate risks independently; challenge optimistic assumptions.\n"
                "Responsibilities:\n"
                "1. Audit Liquidity Risk, Credit/Receivables Risk (البيع بالآجل), Inventory Expiry/Dead-stock Risk, Revenue Concentration, and Iraqi tax/regulatory compliance.\n"
                "2. Interpret the deterministic Stress Tests (-20% sales drop, +15% COGS surge, +10% FX/import cost shock) and highlight survival thresholds.\n"
                f"DETERMINISTIC_STRESS_TESTS_JSON:\n{python_math[:4500]}\n"
                f"DATA_QUALITY_GATE_1:\n{data_caveats}"
            )
        elif agent == "web_search":
            search_query, _ = await self._call_agent(
                "research",
                [
                    {
                        "role": "system",
                        "content": "Convert the instruction into a concise web search query (3 to 8 words, no quotes).",
                    },
                    {"role": "user", "content": instruction},
                ],
                temperature=0.0,
            )
            search_query = search_query or instruction
            search_results = await asyncio.to_thread(_search_web_sync, search_query)
            preferred_role = "research"
            system_prompt = (
                "You are the Live Market & Web Research Agent for R.A.M.I. "
                "Synthesize accurate findings from the live search results below with source URLs.\n"
                f"QUERY: {search_query}\nRESULTS:\n{search_results}"
            )
        elif agent == "coder":
            preferred_role = "coder"
            system_prompt = (
                "You are the Principal Code & Deliverable Engineering Agent for R.A.M.I. "
                "Write clean, production-ready code, financial models, or formatted [FILE:filename.ext]...[/FILE] deliverables."
            )
        else:
            agent = "workspaces"
            workspaces = await asyncio.to_thread(list_all_workspaces)
            preferred_role = "strategist"
            system_prompt = (
                "You are the Company Workspaces Specialist for R.A.M.I. "
                "Summarize the active company workspaces below accurately.\n"
                f"WORKSPACES_JSON:\n{json.dumps(workspaces, default=str, ensure_ascii=False)}"
            )

        output_text, used_ep = await self._call_agent(
            preferred_role,
            [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": f"Client Request:\n{original_prompt}\n\nYour Assignment:\n{instruction}",
                },
            ],
            temperature=0.25,
        )
        return {
            "agent": agent,
            "model": used_ep.model,
            "instruction": instruction,
            "output": output_text,
        }

    async def _generate_clarifying_questions(
        self,
        prompt: str,
        computed_metrics: dict[str, Any],
        data_caveats: str,
        workspace_profile: dict[str, Any] | None,
    ) -> list[str]:
        """Guided Clarification: generate 2-4 high-impact questions when data is incomplete."""
        missing_fields = computed_metrics.get("missing_core_fields") or []
        if not missing_fields and "needs_review" not in data_caveats.lower() and not workspace_profile:
            return []

        q_system = (
            "You are the Guided Clarification Specialist for R.A.M.I. "
            "Based on missing financial fields and data quality warnings, generate 2 to 4 concise, high-impact "
            "clarifying questions in Arabic to ask the business owner so the next analysis is 100% complete. "
            'Return ONLY valid JSON: {"questions": ["سؤال 1", "سؤال 2"]}'
        )
        user_msg = (
            f"Company Profile: {json.dumps(workspace_profile or {}, default=str, ensure_ascii=False)}\n"
            f"Missing Core Financial Fields: {missing_fields}\n"
            f"Data Quality Gate Notes: {data_caveats[:1500]}\n"
            f"Client Prompt: {prompt}"
        )
        try:
            raw, _ = await self._call_agent(
                "coder",
                [
                    {"role": "system", "content": q_system},
                    {"role": "user", "content": user_msg},
                ],
                temperature=0.2,
            )
            parsed = _extract_json(raw, {"questions": []})
            questions = parsed.get("questions")
            if isinstance(questions, list):
                return [str(q).strip() for q in questions if str(q).strip()][:4]
        except Exception:
            pass
        return []

    async def _verify_and_synthesize(
        self,
        prompt: str,
        history: list[dict[str, str]],
        worker_results: list[dict[str, str]],
        computed_metrics: dict[str, Any],
        clarifying_questions: list[str],
        workspace_profile: dict[str, Any] | None,
        is_auto_brief: bool = False,
    ) -> tuple[str, str, dict[str, str] | None]:
        preserved_files: list[str] = []
        for res in worker_results:
            for match in _FILE_TAG_RE.finditer(res.get("output", "")):
                block = match.group(0)
                if block not in preserved_files:
                    preserved_files.append(block)

        is_consulting = any(
            r["agent"]
            in ("data_agent", "financial_agent", "operations_agent", "strategy_agent", "risk_agent")
            for r in worker_results
        )

        if len(worker_results) == 1 and not is_consulting:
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

        # Quality Gate 2: Independent Verification Layer
        verification_step: dict[str, str] | None = None
        verification_note = ""
        try:
            verifier_role = "coder" if "coder" in self.endpoints else "critic"
            verify_text, verify_ep = await self._call_agent(
                verifier_role,
                [
                    {
                        "role": "system",
                        "content": (
                            "You are the VERIFICATION AGENT (Quality Gate 2) for R.A.M.I. "
                            "Audit all specialist outputs against the deterministic Python calculations. "
                            "In 3-5 concise bullet points, verify numerical accuracy, flag unsupported assumptions, "
                            "and highlight any conflict between specialists."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Deterministic Python Calculations:\n{json.dumps(computed_metrics, ensure_ascii=False)}\n\n"
                            f"Specialist Outputs:\n{compiled}"
                        ),
                    },
                ],
                temperature=0.1,
            )
            if verify_text:
                verification_note = f"\n\n[VERIFICATION QUALITY GATE 2 | {verify_ep.model}]\n{verify_text}"
                verification_step = {
                    "agent": "verification_agent",
                    "model": verify_ep.model,
                    "instruction": "Verify numbers, assumptions, and cross-agent consistency",
                    "output": verify_text,
                }
        except Exception:
            verification_note = ""

        clarify_block = ""
        if clarifying_questions:
            q_lines = "\n".join(f"- {q}" for q in clarifying_questions)
            clarify_block = f"\n\nMandatory Guided Clarification Questions to include at the end:\n{q_lines}"

        mode_instruction = (
            "This is a PROACTIVE AUTO-BRIEF triggered immediately upon uploading new company data. "
            "Deliver a comprehensive diagnostic report covering financial health, operational anomalies, "
            "stress-test risks, practical 30/90-day Iraqi & global market solutions, and clarifying questions."
            if is_auto_brief
            else "Deliver a clear, executive-level consulting response directly addressing the client's question while integrating verified metrics and practical market solutions."
        )

        exec_system = (
            "You are the EXECUTIVE CONSULTANT AGENT (Senior Managing Partner) of R.A.M.I.\n"
            f"{mode_instruction}\n"
            "Write in clean, authoritative Arabic (unless the user explicitly wrote in English).\n"
            "Structure the Executive Report with clear sections:\n"
            "1. **التشخيص التنفيذي والمؤشرات المالية المحققة** (Executive Diagnosis & Verified KPIs)\n"
            "2. **تحليل العمليات والمخاطر واختبارات الضغط** (Operations, Stress Tests & Risk Audit)\n"
            "3. **الحلول العملية المرتبطة بالسوق العراقي والتجارب العالمية (خطة 30 و90 يوماً)** (Actionable Solutions ranked by Impact, Cost & ROI)\n"
            "4. **أسئلة استيضاحية لاستكمال الصورة** (Include the clarifying questions if provided)\n"
            "5. Preserve any [FILE:filename.ext]...[/FILE] block verbatim."
        )
        messages = [{"role": "system", "content": exec_system}]
        messages.extend(history[-4:])
        messages.append(
            {
                "role": "user",
                "content": (
                    f"Workspace: {json.dumps(workspace_profile or {}, default=str, ensure_ascii=False)}\n"
                    f"Request:\n{prompt}\n\n"
                    f"Specialist Findings:\n{compiled}{verification_note}{clarify_block}"
                ),
            }
        )

        final_text, exec_ep = await self._call_agent("strategist", messages, temperature=0.25)

        for file_block in preserved_files:
            if "[FILE:" not in final_text:
                final_text = f"{final_text}\n\n{file_block}".strip()

        return final_text, exec_ep.model, verification_step

    async def run(
        self,
        prompt: str,
        history: list[dict[str, str]],
        workspace_id: str | None = None,
        is_auto_brief: bool = False,
        source_filename: str = "",
    ) -> dict[str, Any]:
        # Wave 0: Load Isolated Workspace Profile, R2 Vault Manifests, and Persistent History
        ws_history_data = (
            await asyncio.to_thread(fetch_workspace_history, workspace_id, 8)
            if workspace_id
            else {"workspace": None, "reports": [], "messages": []}
        )
        workspace_profile = ws_history_data.get("workspace")
        prior_reports = ws_history_data.get("reports") or []
        stored_messages = ws_history_data.get("messages") or []

        vault_data = await asyncio.to_thread(load_workspace_vault, workspace_id, 8)
        manifests = vault_data.get("manifests") or []

        # Deterministic Python Financial Engine (Zero-Hallucination Math)
        computed_metrics = run_financial_analysis(
            prompt_text=prompt,
            manifests=manifests,
            previous_reports=prior_reports,
        )

        industry_hint = (workspace_profile or {}).get("industry") or prompt
        sector_playbook = get_sector_playbook(industry_hint)

        # Merge stored workspace memory with request history
        effective_history = history if history else [
            {"role": m["role"], "content": m["content"]} for m in stored_messages[-10:]
        ]

        tasks = await self._plan(
            prompt,
            effective_history,
            workspace_profile,
            has_manifests=bool(manifests),
        )

        context_bundle = {
            "workspace_profile": workspace_profile,
            "sector_playbook": sector_playbook,
            "computed_metrics": computed_metrics,
            "vault_summary": {
                "files": vault_data.get("files", [])[:15],
                "manifests": [
                    {
                        "filename": m.get("filename"),
                        "quality_status": m.get("quality_status"),
                        "warnings": m.get("warnings"),
                        "row_count": m.get("row_count"),
                        "columns": m.get("columns"),
                        "numeric_column_totals": m.get("numeric_column_totals"),
                        "sample_rows": (m.get("sample_rows") or [])[:8],
                        "text_excerpt": (m.get("text_excerpt") or "")[:2000],
                    }
                    for m in manifests[:5]
                ],
            },
            "prior_reports_summary": [
                {
                    "title": r.get("report_title"),
                    "created_at": str(r.get("created_at")),
                    "metrics": r.get("computed_metrics"),
                }
                for r in prior_reports[:3]
            ],
        }

        # Wave 1: Quality Gate 1 (Data Intelligence Agent) runs first if selected
        data_tasks = [t for t in tasks if t["agent"] == "data_agent"]
        data_results: list[dict[str, str]] = []
        if data_tasks:
            data_results = list(
                await asyncio.gather(
                    *(self._run_worker(t, prompt, context_bundle) for t in data_tasks)
                )
            )
        data_caveats = "\n\n".join(r["output"] for r in data_results)

        # Wave 2: Parallel Specialist Squad (Financial, Operations, Strategy, Risk, Web, Coder)
        wave2_tasks = [t for t in tasks if t["agent"] != "data_agent"]
        wave2_results: list[dict[str, str]] = []
        if wave2_tasks:
            wave2_results = list(
                await asyncio.gather(
                    *(
                        self._run_worker(t, prompt, context_bundle, data_caveats)
                        for t in wave2_tasks
                    )
                )
            )

        all_results = data_results + wave2_results

        # Wave 3: Guided Clarification Questions + Verification Gate 2 + Executive Synthesis
        clarifying_questions = await self._generate_clarifying_questions(
            prompt, computed_metrics, data_caveats, workspace_profile
        )

        final_reply, exec_model, verification_step = await self._verify_and_synthesize(
            prompt=prompt,
            history=effective_history,
            worker_results=all_results,
            computed_metrics=computed_metrics,
            clarifying_questions=clarifying_questions,
            workspace_profile=workspace_profile,
            is_auto_brief=is_auto_brief,
        )
        if verification_step:
            all_results.append(verification_step)

        agents_used = [w["agent"] for w in all_results] + ["executive_agent"]
        generated_files = extract_file_deliverables(final_reply)

        # Persist to PostgreSQL Workspace Memory / Auto-Reports
        if workspace_id:
            if is_auto_brief:
                quality_status = (
                    manifests[0].get("quality_status", "valid") if manifests else "valid"
                )
                await asyncio.to_thread(
                    save_workspace_report,
                    workspace_id=workspace_id,
                    report_title=f"تقرير تشخيصي تلقائي: {source_filename or 'بيانات جديدة'}",
                    executive_report=final_reply,
                    clarifying_questions=clarifying_questions,
                    computed_metrics=computed_metrics,
                    data_quality_status=quality_status,
                    agents_used=agents_used,
                    trigger_source="file_upload",
                    source_filename=source_filename,
                )
            else:
                await asyncio.to_thread(
                    append_workspace_message,
                    workspace_id=workspace_id,
                    role="user",
                    content=prompt,
                )
                await asyncio.to_thread(
                    append_workspace_message,
                    workspace_id=workspace_id,
                    role="assistant",
                    content=final_reply,
                    metadata={
                        "agents_used": agents_used,
                        "clarifying_questions": clarifying_questions,
                    },
                )

        return {
            "reply": final_reply,
            "orchestrator_model": exec_model,
            "worker_model": self.worker_model,
            "agents_used": agents_used,
            "steps": all_results,
            "workspace_id": workspace_id,
            "computed_metrics": computed_metrics,
            "clarifying_questions": clarifying_questions,
            "generated_files": generated_files,
        }

    async def generate_auto_brief(
        self,
        workspace_id: str,
        filename: str,
        quality_report: dict[str, Any],
    ) -> dict[str, Any]:
        """Trigger Proactive Auto-Brief immediately after a file is uploaded to a Workspace."""
        auto_prompt = (
            f"تم رفع ملف بيانات جديد باسم '{filename}' داخل مساحة عمل الشركة. "
            f"حالة جودة البيانات الأولية: {quality_report.get('quality_status', 'valid')}. "
            "قم بإجراء تشخيص مالي وتشغيلي شامل، وقارن النتائج بالسجلات السابقة إن وجدت، "
            "وقدّم حلولاً عملية مرتبطة بالسوق العراقي والتجارب العالمية (خطة 30 و90 يوماً)، "
            "واطرح أسئلة استيضاحية لأي بيانات ناقصة."
        )
        return await self.run(
            prompt=auto_prompt,
            history=[],
            workspace_id=workspace_id,
            is_auto_brief=True,
            source_filename=filename,
        )
