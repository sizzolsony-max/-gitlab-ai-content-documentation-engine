# GitLab AI Content & Documentation Engine — Submission Coverage Matrix

This document maps the specific GitLab product brief and its 10-category, 100-point project rubric to repository evidence. It separates implemented features from test evidence and live verification. A feature is not marked production-ready merely because a route or component exists.

## Product brief: problem, users, goal, and success criteria

**Business problem:** GitLab's release-driven engineering pace creates a recurring gap between technical change and the release notes, documentation, API references, onboarding guides, and developer content needed to explain it. Manual context gathering and review compete for writer and engineering time.

**Target users:** technical writers/documentation owners, product managers and product owners, engineering/technical reviewers, developer relations, and publishing approvers.

**Product goal:** turn structured technical inputs and approved source context into review-ready, source-referenced content through a visible multi-stage workflow, while retaining human approval before publication preparation.

**Prototype success criteria:**
- Accept a content request with content type, audience, product area, channel, owner/reviewer, raw technical input, and source links.
- Assemble a context pack and expose retrieved references, source-backed facts, and evidence gaps.
- Execute and trace five specialist workflow stages; clearly distinguish live CrewAI execution from deterministic fallback.
- Produce editable, versioned Markdown and expose quality/risk signals.
- Allow a reviewer decision and prevent export before approval.
- Prepare Markdown export and provide an optional GitLab branch/commit/merge-request adapter.
- Preserve job, review, and export events for operational inspection.

Cycle-time reduction, reviewer rework reduction, and production factuality have not been measured with a real GitLab team; they are intended outcomes, not claimed results.

## Product surfaces and user journeys

| Brief surface / journey | Implemented experience | Evidence and limitation |
|---|---|---|
| Content Intake Workspace | Structured content job intake for five content types: release notes, technical docs, developer blog, API reference, onboarding guide. Captures audience, product area, channel, owner, reviewer, raw text, source links, expected length. | frontend intake UI; backend/schemas.py and POST /api/content-jobs. Inputs are text/source URLs; generic PDF/document upload and OCR are not implemented. |
| Context Builder | Normalizes job context, retrieves seeded GitLab knowledge, separates unverified input from curated source-backed facts, surfaces gaps and candidate-fetched sources. | ai/crew.py, ai/retrieval.py, data/knowledge_seed.py, POST /api/context-pack. |
| Agent Workflow Console | Displays five named stages and execution logs. | ai/crewai_orchestrator.py; POST /api/agent-workflow/run. Live provider execution is opt-in; fallback is deterministic. |
| Review-Ready Draft Editor | Markdown editing, versions, quality signals, review decision, selected stage refinement. | backend/main.py, review/refine APIs, draft/version records. Section-level inline comments and visual side-by-side version diff are not established. |
| Style & Knowledge Library | Seeded GitLab style guidance, templates/reference entries exposed in the product. | ai/prompts.py, data/knowledge_seed.py. A full admin CRUD/approval lifecycle for knowledge assets is not implemented. |
| Publishing Operations Dashboard | Basic job counts, review/approval status, rework rate, average quality, and audit events. | GET /api/metrics; generation latency currently returns null; approval-cycle time and full throughput analytics are not implemented. |
| Release notes preparation | Seeded GitLab 16.0 per-cache fallback-key scenario. | data/knowledge_seed.py; use as the primary demo journey. |
| Technical docs / blog / API reference / onboarding | Content-type options and prompt/workflow path exist. | End-to-end quality has not been separately benchmarked for all five types; do not claim five separately validated scenarios. |

## Architecture and data flow

~~~mermaid
flowchart TD
  U[Writer / Product / Engineering reviewer] --> FE[Next.js product surfaces]
  FE --> API[FastAPI REST API]
  API --> DB[(SQLAlchemy: local SQLite / deployed PostgreSQL)]
  API --> CTX[Context builder]
  CTX --> RET[Hybrid retriever]
  RET --> KB[Curated GitLab knowledge seed]
  CTX --> E[Evidence labels and gaps]
  E --> CREW[Optional CrewAI sequential workflow]
  CREW --> A1[Context Reader]
  A1 --> A2[Documentation Writer]
  A2 --> A3[Technical Reviewer]
  A3 --> A4[Tone Optimizer]
  A4 --> A5[Publishing Coordinator]
  A5 --> Q[Heuristic quality evaluator]
  Q --> H[Human review gate]
  H --> X[Approved Markdown export]
  X --> MR[Optional GitLab branch / commit / MR]
  LLM[Optional Gemini via LiteLLM] -. opt-in .-> CREW
  WEB[Optional official GitLab source fetch] -. candidate/unverified .-> CTX
~~~

| Layer | Current implementation | Trade-off / limitation |
|---|---|---|
| Frontend | Next.js 14, React, TypeScript, Tailwind; six product areas. | Preview deployment exists; final cross-service workflow must be rechecked after backend deploy. |
| API/service | FastAPI, Pydantic request validation, modular AI/retrieval/publishing modules. | No authenticated identity provider or server-verified RBAC. |
| Orchestration | Five CrewAI agents/tasks in Process.sequential; explicit deterministic fallback. | Runs synchronously inside API process; no durable queue, worker pool, or resumable distributed execution. |
| LLM | Optional Gemini through LiteLLM-compatible CrewAI model. | Live execution not yet confirmed on the current deployment; provider previously returned HTTP 503. |
| Retrieval | Curated local GitLab knowledge seed; lexical retrieval and optional embedding + lexical hybrid ranking. | Small corpus; no maintained persistent vector database, corpus ingestion pipeline, or retrieval benchmark. |
| Data | SQLAlchemy; local SQLite and deployed Render PostgreSQL configuration. | No documented migration/backup/retention process or enterprise data governance. |
| Publishing | Markdown export; optional GitLab branch, commit, and MR adapter. | External MR transaction not independently verified. Markdown export is not proof of a real MR. |
| Observability | Job states, stage logs, application audit events, basic metrics endpoint. | Audit data is mutable, not tamper-proof; latency, cost, approval cycle, and detailed error dashboards are incomplete. |

## Rubric checklist — exact project-specific scoring (100 points)

| Rubric category | Points | Evidence in this repository | Status / gap before claiming full credit |
|---|---:|---|---|
| Product Understanding & Business Framing | 10 | Product problem, urgency, user roles, goal, journeys, and success criteria documented here and in the final report. | [x] Business framing documented. [ ] Do not claim measured cycle-time or productivity gains; no production baseline exists. |
| Product Experience | 12 | Six product areas: intake, context builder, workflow console, draft editor, style/knowledge library, operations dashboard. | [x] Core surfaces implemented. [ ] Generic file/PDF upload, inline comments, visual version diff, and knowledge-library admin CRUD are not implemented/verified. |
| Backend and API Implementation | 12 | FastAPI routes for job creation/list/read, context pack, workflow, review, refine, export, GitLab MR, metrics; Pydantic schemas and SQLAlchemy. | [x] Core routes and validation exist. [ ] No authenticated RBAC; no durable async queue; metrics are partial; API review route is job-ID based rather than a separate draft resource. |
| Multi-Agent AI Workflow | 16 | Five named specialist agents and dependent tasks with sequential Crew orchestration; fallback path and execution-mode trace. | [x] Agent architecture and tests exist. [ ] Fresh live deployment run must report crewai_sequential_multi_agent to prove live CrewAI; fallback is not live agent execution. |
| Prompt Engineering and Structured Outputs | 10 | Specialist prompt instructions, style/tone constraints, evidence boundaries, content schemas, stage-specific tasks, version label. | [x] Prompt strategy implemented. [ ] Prompt version is not a full prompt registry/change-history interface; structured output quality needs per-content-type evaluation. |
| Data, Retrieval, and Knowledge Quality | 10 | Curated source entries, source IDs/URLs, lexical and optional embedding retrieval, evidence-gap labels, guarded official-source fetch. | [x] Prototype retrieval and data flow implemented. [ ] No persistent vector store, automated freshness checks, full document ingestion/OCR, or retrieval benchmark. |
| Reliability, Safety, and Review Governance | 10 | Input validation, fallback, source/citation checks, risk flags, human approval gate, export block, audit events, tests. | [x] Basic guardrails and approval workflow implemented. [ ] Heuristic lexical checks are not semantic verification; reviewer identity/role is not authenticated; audit log is not immutable; adversarial/security coverage is limited. |
| Deployment Readiness | 8 | Vercel frontend, Render FastAPI service, environment-based secrets, health endpoint, Swagger, SQLAlchemy PostgreSQL deployment configuration. | [x] Public hosting configured. [ ] Confirm current branch commit deployed, live frontend/backend connectivity, fresh end-to-end job, and live CrewAI mode. |
| Documentation and Repository Quality | 7 | README, final project report, architecture/evaluation plan, demo script, this matrix, tests, CI. | [x] Documentation and CI present. [ ] Add final screenshots and video URL; ensure every published link matches the final deployment. |
| Demonstration Quality and Team Collaboration | 5 | Demo script and individual contribution statement. | [x] Individual ownership is documented truthfully. [ ] Owner must record the end-to-end demo and share it as Anyone with link / Viewer. |

## Test and verification evidence

| Check | Evidence / current state |
|---|---|
| Backend tests + frontend build | GitHub Actions run [51020713995](https://github.com/sizzolsony-max/-gitlab-ai-content-documentation-engine/actions/runs/51020713995) passed on PR #13 head 753fe8556f6e24999dca947fec1b7f5ecaad7e23. |
| PR #13 | Open, draft, mergeable; base submission/crewai-multi-agent. Changes include safe draft re-evaluation, test, CI trigger, README, and this matrix. |
| Render backend | Service is configured on submission/crewai-multi-agent; observed live deployment commit a6784af99e94d9eda034cbcc85788538dde1dc83. The PR #13 changes are not live until merged and deployed. |
| Vercel preview | Preview deployment is Ready for the improvement branch. Recheck frontend-to-backend behavior after final backend deployment. |
| Live CrewAI/Gemini run | Not confirmed. Previous provider attempt returned HTTP 503 and used deterministic fallback. |
| Actual GitLab MR | Not confirmed; automated publisher tests mock GitLab API responses. |
| Demo video | Pending owner recording and Google Drive sharing. |

## Honest limitations to disclose

1. Live CrewAI/Gemini execution must be proven by run metadata; configured credentials alone are insufficient.
2. GitLab publishing code exists, but a real external branch/commit/MR has not been verified.
3. Reviewer identity and role are supplied in the request; this is not authenticated production RBAC.
4. Evaluation uses lexical/source-anchor heuristics, not semantic entailment or a factuality probability.
5. The knowledge corpus is a small curated local set; embeddings are optional and not a persistent vector DB.
6. Generic file upload/PDF parsing/OCR is not implemented; intake is structured metadata, text, and source links.
7. The app runs workflow stages synchronously; durable queues/workers, retry recovery, and multi-tenant scale are future work.
8. Audit history is application-level mutable data, not an immutable compliance log.
9. Cycle-time reduction, rework reduction, and latency/cost have not been measured on a production evaluation set.

## Final submission gates

- [ ] Merge only after CI is green and the PR diff is reviewed; deploy the resulting submission branch revision.
- [ ] Confirm Vercel preview/production URL is the one placed in README and submission form.
- [ ] Confirm Render health and Swagger are accessible.
- [ ] Run a fresh job from intake through context retrieval, workflow, draft edit, review, and approved export.
- [ ] Record actual execution mode; say CrewAI only if metadata confirms it.
- [ ] Show export blocked before approval and successful after approval.
- [ ] If claiming GitLab publishing, verify the actual branch, commit, and MR URL; otherwise present Markdown export honestly.
- [ ] Add current UI screenshots and verify all docs links.
- [ ] Upload the demo to Google Drive with Anyone with the link → Viewer.
- [ ] Submit the GitHub repository, live application, and demo video links.

**Scoring note:** This is a project-evidence checklist, not an awarded or predicted mark. Unverified items remain open until demonstrated.
