# LOGOS Personal — Repair and Development Plan

**Branch:** `logos-personal-dev`  
**Base:** `main`  
**Status:** Planning only — no application code changed  
**Scope:** Preserve the existing JARVIS/LOGOS product and incrementally add LOGOS Personal.

## 1. Goals

- Repair and test API authentication before exposing the backend to an iPhone app.
- Preserve existing business/financial workflows and the current web UI.
- Add a single-owner personal assistant mode with persistent memory, task orchestration, tool permissions, and execution audit trails.
- Reuse existing providers, database, storage, and orchestration where appropriate.
- Keep all changes isolated on this branch until reviewed and tested.

## 2. Findings from source inspection

These are code-review findings and still require runtime verification:

1. `app/main.py` calls `register_middlewares(app)`, while `app/middleware.py` defines `register_middlewares(app, settings)`. The mismatch is caught by a broad exception handler, allowing startup to continue without the intended middleware registration.
2. `app/security.py` includes `declare_openapi_auth`; documenting an auth header in OpenAPI is not itself request authentication.
3. Health endpoints should expose only minimal liveness information publicly, not secrets, environment values, provider details, or internal diagnostics.
4. The frontend stores state in `localStorage` (including a `jv` key). Inspect whether credentials or service tokens are persisted there before using it for mobile authentication.
5. CORS configuration appears in more than one place. Establish one authoritative configuration and test it.
6. The repository contains a FastAPI/Python backend, an HTML/JavaScript frontend, an orchestrator, database and storage packages, and Vercel deployment configuration. Preserve these during initial hardening.

## 3. P0 — Authentication repair

- Keep the product single-owner for now; do not introduce user registration or multi-tenant roles.
- Treat the current service token as a server-side bootstrap secret only. Never embed it in shipped JavaScript, HTML, a mobile app bundle, or a public repository.
- Validate credentials on every protected API request through one shared authentication dependency or middleware.
- Use constant-time comparison for secret verification.
- Fail closed: missing or invalid security configuration must prevent protected routes from being served. Do not silently continue after middleware registration errors.
- Return consistent `401` for missing/invalid credentials and `403` when an authenticated request lacks a required permission.
- Keep public health checks minimal and separate from protected diagnostics.
- Add rate limiting to authentication/bootstrap endpoints where the hosting architecture permits it.
- Never log bearer tokens, service tokens, session cookies, or sensitive prompt/file contents.

### Mobile-ready session model

- The iPhone app authenticates through a secure bootstrap flow.
- Exchange the bootstrap credential server-side for a short-lived, revocable device session.
- Store native app session credentials in iOS Keychain.
- For browser sessions, prefer Secure, HttpOnly, SameSite cookies where compatible; do not rely on localStorage for long-lived secrets.
- Support session revocation and credential rotation. Keep the initial implementation single-owner.

### Required tests

- Protected endpoint + no credential => `401`.
- Protected endpoint + invalid credential => `401`.
- Protected endpoint + valid credential => expected success.
- Public liveness endpoint => minimal success without authentication.
- Invalid/missing server auth configuration => startup or protected-route failure, never silent bypass.
- CORS allows only explicitly configured origins and rejects untrusted origins.
- Error responses and logs do not reveal secret values.

## 4. P1 — Configuration, health, and deployment

- Pass the validated settings object consistently during app construction and middleware registration.
- Remove broad exception handling that hides security initialization failures; fail startup when security cannot initialize.
- Make health checks read from the same validated settings source used by the application.
- Consolidate CORS configuration into one location.
- Review Vercel runtime compatibility, environment variable names, timeouts, and startup behavior.
- Confirm that Cloudflare R2/B2 use is storage integration, not evidence that FastAPI is hosted on Cloudflare Workers.
- Document required environment variable names only; never commit their values.

## 5. P1 — Frontend credential review

Inspect the authentication lifecycle in `index.html` and related JavaScript:

- Identify where service tokens are entered, stored, transmitted, and cleared.
- Remove any long-lived server secret from client-side storage.
- Keep UI preferences and non-sensitive state separate from authentication.
- Ensure logout clears the client session and revokes the server session where applicable.
- Avoid breaking the existing LOGOS interface or business workflows.

## 6. P2 — LOGOS Personal architecture

Proposed modules (targets, not existing files):

- `app/routes/personal.py` — personal API endpoints.
- `app/personal/tasks.py` — task state machine and persistence.
- `app/personal/planner.py` — plan generation and dependencies.
- `app/personal/memory.py` — personal memory retrieval and updates.
- `app/personal/permissions.py` — tool scopes and approval requirements.
- `app/personal/sessions.py` — device sessions and revocation.
- `app/personal/audit.py` — append-only execution events.
- `app/tools/registry.py` — allowlisted tools with typed schemas.
- `app/personal/executor.py` — controlled execution and result verification.

Personal and Business modes should have separate data scopes and authorization boundaries while reusing model-provider adapters and selected orchestration primitives.

## 7. P2 — Autonomous execution safety

Each task should persist:

- User objective and originating context.
- Proposed plan and dependencies.
- Tool names and permission scopes.
- State: `queued`, `running`, `waiting_for_approval`, `succeeded`, `failed`, or `cancelled`.
- Outputs and verification evidence.
- Audit events, timestamps, and retry count.

Require explicit approval for irreversible or sensitive actions such as payments, permanent deletion, publishing as the user, external sharing of private data, and account/security changes. Provide cancellation, timeouts, bounded retries, and idempotency where possible.

## 8. P3 — iPhone application

1. Preserve the current web UI and secure its backend API.
2. Package the existing interface with Capacitor as an initial iPhone shell if compatible.
3. Add native iOS capabilities through plugins: Keychain-backed sessions, Share Sheet, Shortcuts/App Intents, notifications, and audio capture.
4. Evaluate a full SwiftUI client later if deeper native behavior justifies it.

Long-running tasks execute on the backend, not depend on the app remaining open. iOS does not permit unrestricted background monitoring or control of other apps.

## 9. Delivery sequence and acceptance gates

| Step | Deliverable | Acceptance gate |
|---|---|---|
| 0 | Baseline snapshot and branch isolation | `main` unchanged; branch starts from `main` |
| 1 | Auth middleware/dependency repair | All auth tests pass; no fail-open path |
| 2 | Health/CORS/config hardening | Public health is minimal; CORS tests pass |
| 3 | Frontend credential cleanup | No server secret in browser bundle/storage |
| 4 | Personal task and audit foundation | Tasks persist and can be cancelled/reviewed |
| 5 | Memory and permissions | Personal/business data scopes separated |
| 6 | Tool registry and executor | Allowlisted tools, validation, approval gates |
| 7 | iPhone integration | Keychain session, share flow, shortcuts, notifications |
| 8 | Staging validation | Existing business flows pass regression tests |

Do not merge into `main` until automated tests, deployment checks, and regression checks for existing business workflows pass.

## 10. Immediate next actions

1. Verify this branch points to the current `main` commit.
2. Add a focused test suite for current authentication behavior before changing it.
3. Implement P0 in small reviewable commits on this branch.
4. Inspect actual Vercel environment configuration without exposing secret values.
5. Only then proceed to Personal Core.

**Safety note:** This document is a plan, not evidence that vulnerabilities have been runtime-exploited or that repairs have been implemented.
