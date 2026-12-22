# GitLab: AI Content & Documentation Engine
## Final Project Report

**Project type:** Deployed prototype  
**Frontend:** https://gitlab-ai-content-documenta-git-c538c6-sizzolsony-maxs-projects.vercel.app  
**Backend:** https://gitlab-ai-content-engine-crewai-preview.onrender.com  
**API documentation:** https://gitlab-ai-content-engine-crewai-preview.onrender.com/docs  
**Source repository:** https://github.com/sizzolsony-max/-gitlab-ai-content-documentation-engine  
**Demo video:** Pending upload — add the viewable Google Drive URL before final submission.

---

## 1. Executive overview

GitLab works in a release-driven environment where engineering changes must be explained clearly to developers, customers, and internal teams. Release notes and technical documentation need to be accurate, consistent, and available close to the time a feature ships. Preparing this material manually can require writers and engineers to collect context from merge requests, release notes, product updates, and existing documentation before drafting and reviewing the content.

The **AI Content & Documentation Engine** is a web-based prototype that demonstrates a governed workflow for converting technical inputs into structured documentation drafts. A user creates a content job, reviews a context package assembled from the supplied input and a curated knowledge set, runs a five-stage content pipeline, inspects the generated draft and quality signals, records a human review decision, and prepares an approved draft for export.

The system is designed to accelerate the first-draft and review-preparation stages. It does not replace engineering verification, editorial judgment, or final human approval. Source references and quality indicators help reviewers understand what the draft is based on and where further verification is needed.

This submission is a working prototype rather than a complete enterprise GitLab integration. The codebase implements five specialist CrewAI agents and tasks orchestrated by a sequential Crew, supported by hybrid lexical/embedding retrieval over a small seeded knowledge base (semantic mode is opt-in), optional guarded fetching of official GitLab pages, and a human review gate. A deterministic grounded fallback remains available when live model execution is disabled or unavailable. The Render environment contains a Gemini credential, but a recent live provider attempt returned HTTP 503 and the application fell back to grounded synthesis; successful live CrewAI execution must still be confirmed from a fresh run's execution-mode metadata. This is an individual project completed independently by the project owner; no team contribution is being claimed. The known boundaries are documented so that prototype capabilities are not confused with future architecture goals.

## 2. Problem statement and business value

Technical teams often receive documentation inputs in different forms: release summaries, issue descriptions, API changes, code-change notes, and product briefs. Writers must consolidate these inputs, identify reliable facts, select the right content format, and check the draft with technical reviewers.

The prototype addresses four practical needs:

1. **Reduce preparation effort:** organize raw input and relevant reference material into a context package before drafting.
2. **Improve consistency:** use reusable prompts and style guidance for structured Markdown output.
3. **Make review visible:** show workflow stages, source references, quality checks, and review status.
4. **Preserve accountability:** require an approval decision before export and distinguish unverified input from curated evidence.

Expected value includes a faster starting point for documentation work, more consistent structure, clearer review handoffs, and earlier visibility of missing or unsupported information. These are intended benefits; cycle-time reduction has not yet been measured in a production team.

## 3. Product scope and user experience

The deployed interface is organized around the content-job lifecycle.

### 3.1 Content intake

The user provides the content request and its context, including a title, content type, product area, audience, channel, owner/reviewer details, and technical input. This creates a trackable content job.

### 3.2 Context builder

The backend normalizes the submitted information, retrieves related entries from the seeded knowledge base, separates intake statements from curated source-backed facts, and identifies gaps or items that need verification. This step is intended to prevent unverified user notes from being silently treated as established product facts.

### 3.3 Workflow console

The interface displays the five sequential stages and their execution trace:

- Context Reader
- Documentation Writer
- Technical Reviewer
- Tone Optimizer
- Publishing Coordinator

The stages produce intermediate workflow information and a final draft. When live model execution is enabled, these are five real CrewAI agents—each with a role, goal, backstory, assigned task, and prior-task context—executed through `Crew(process=Process.sequential)`. The fallback mode uses deterministic Python synthesis and is labelled separately.

### 3.4 Draft and review workspace

The user can inspect and edit the generated Markdown, review source references and quality flags, and record a review decision. Supported refinement controls allow selected stages to be rerun.

### 3.5 Knowledge and operations views

The application exposes the seeded knowledge/style material and operational job information, including metrics and audit-history events recorded by the application.

## 4. End-to-end workflow

1. **Submit input:** create a content job with the requested content type, audience, channel, and source notes.
2. **Prepare context:** normalize the input and retrieve relevant material from the local knowledge set.
3. **Identify evidence boundaries:** keep user-provided statements separate from curated reference facts and flag missing or uncertain details.
4. **Run the workflow:** execute the five sequential content stages.
5. **Generate and refine:** create a structured Markdown draft and apply technical-review, tone, and structure checks.
6. **Evaluate:** calculate transparent heuristic signals such as claim-to-source lexical coverage, required-source citation completeness, structural checks, and risk deductions.
7. **Review:** a human reviewer records an approval or other review decision.
8. **Export:** the API enforces the approval gate before preparing the export payload.

The Markdown/CMS export endpoint prepares content for downstream use. A separate optional GitLab publishing endpoint can create a documentation branch, commit the approved file, and open a merge request. The backend credentials are configured, but a real branch/commit/merge-request transaction has not yet been verified. The application never merges the request automatically; a human must review and merge it.

## 5. AI workflow, prompts, and quality controls

### 5.1 Workflow responsibilities

| Stage | Responsibility |
|---|---|
| Context Reader | Organizes intake and retrieved reference material into a usable context package. |
| Documentation Writer | Produces a structured Markdown draft for the selected content request. |
| Technical Reviewer | Checks draft statements against available context and flags items requiring verification. |
| Tone Optimizer | Applies style and audience guidance to improve clarity and consistency. |
| Publishing Coordinator | Prepares document metadata and the review/export handoff. |

### 5.2 LLM configuration

The repository includes an opt-in CrewAI multi-agent path backed by a LiteLLM-compatible model. It is disabled by default. To use it, an operator must explicitly enable `ENABLE_LIVE_LLM_DRAFTING=true` and configure `GEMINI_API_KEY` (or a supported provider credential) on the backend. The crew creates five specialist agents and five dependent tasks and executes them in a sequential Crew. Live drafting can run when curated facts exist even if review warnings remain; warnings are preserved and require human verification. Provider calls are bounded by a timeout and retry, and failures fall back to deterministic grounded synthesis. The default demonstration path remains deterministic and reproducible.

### 5.3 Quality evaluation

The evaluator exposes a draft-readiness score breakdown, including supported-claim coverage, required-source citation coverage, risk deductions, and a hallucination-guard status. The score is a transparent heuristic for review prioritization. It is **not** a probability of factual correctness, and lexical overlap does not prove semantic entailment. A reviewer must open and verify the cited source material before approving technical content.

## 6. Data, retrieval, and source grounding

The knowledge layer includes a small curated local seed set. Retrieval supports a hybrid mode that combines embedding similarity (65%) with lexical Jaccard overlap (35%). Semantic mode is opt-in through `ENABLE_SEMANTIC_RETRIEVAL=true` and requires `GEMINI_API_KEY`; the embedding model is configurable with `EMBEDDING_MODEL` (default `gemini/text-embedding-004`). If the provider fails, the retriever falls back to lexical matching. Embedding relevance is only a ranking signal and does not establish factual support. The corpus remains a small in-process seed set, not a persisted vector database or production-scale RAG platform.

The release-note demonstration is grounded in official GitLab documentation and GitLab 16.0 release-note references for per-cache fallback keys. Intake text is not automatically promoted to verified technical evidence. Style guidance is kept separate from technical evidence retrieval.

### Optional live official-source fetching

The repository includes an opt-in fetcher controlled by `ENABLE_LIVE_SOURCE_FETCH` (default: `false`). When enabled, it accepts a limited number of supplied official GitLab URLs, restricts requests to HTTPS on approved GitLab documentation/project hosts, applies timeout and response-size limits, does not follow redirects, and records a content hash and fetch time.

Fetched pages are labelled as candidate/unverified material. They are not automatically promoted to verified claims. Human review remains necessary to confirm source relevance, freshness, and claim support.

## 7. Backend, API, and persistence

The backend is built with Python and FastAPI. The API supports the following core operations:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Health check |
| GET | `/api/knowledge` | View seeded knowledge and demo scenarios |
| GET | `/api/content-jobs` | List content jobs |
| POST | `/api/content-jobs` | Create a content job |
| POST | `/api/context-pack` | Build a context package |
| POST | `/api/agent-workflow/run` | Run the five-stage workflow |
| GET | `/api/content-jobs/{job_id}` | Retrieve job details and workflow output |
| POST | `/api/drafts/{job_id}/review` | Record a review decision |
| POST | `/api/drafts/{job_id}/refine` | Rerun a supported refinement stage |
| POST | `/api/publish/export` | Prepare an approved draft for Markdown/CMS export |
| POST | `/api/publish/gitlab-mr` | Create a GitLab branch, commit, and merge request for an approved draft (backend credentials required) |
| GET | `/api/metrics` | Retrieve operational metrics |

Interactive request and response schemas are available at the deployed FastAPI `/docs` page.

SQLite is used by default for application persistence. The application audit history records key workflow events, but it is not an immutable audit system.

## 8. Technology stack and deployment

| Layer | Implemented technology |
|---|---|
| Frontend | Next.js 14, React, TypeScript, Tailwind CSS |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy |
| AI orchestration | CrewAI agents, tasks, and sequential Crew |
| Model integration | Optional LiteLLM-compatible Gemini integration |
| Retrieval | Optional hybrid embedding similarity + lexical Jaccard matching over curated local knowledge; lexical fallback |
| Persistence | SQLite by default |
| Automated tests | pytest and FastAPI TestClient |
| Frontend hosting | Vercel |
| Backend hosting | Render |
| CI | GitHub Actions for backend tests and frontend production build |

### Live links

- Frontend: https://gitlab-ai-content-documenta-git-c538c6-sizzolsony-maxs-projects.vercel.app
- Backend: https://gitlab-ai-content-engine-crewai-preview.onrender.com
- API docs: https://gitlab-ai-content-engine-crewai-preview.onrender.com/docs
- Repository: https://github.com/sizzolsony-max/-gitlab-ai-content-documentation-engine

## 9. Architecture and evaluation evidence

A separate [architecture and evaluation plan](architecture_evaluation_plan.md) documents the system flow, trust boundaries, API mapping, evaluator definitions, regression/acceptance matrix, security limits, and final demo checklist. It distinguishes automated regression coverage from manual checks and future work so that planned capabilities are not presented as completed evidence.

## 10. Testing and reliability

The repository includes automated tests covering the backend workflow, quality evaluator, and source-fetching guardrails. GitHub Actions runs backend tests and the frontend production build. The latest recorded GitHub Actions run for submission commit `8c443685c729d641bbfd1d4951d871766ba21a05` (run `50877629124`, PR #12) completed successfully. Its backend test and frontend production-build jobs both passed. This verifies the configured automated checks, not live provider execution or external GitLab publishing.

The test strategy covers core job/workflow behavior, evaluator behavior, source-fetching allowlist and disabled-by-default behavior, and invalid source-fetch inputs. A successful CI run demonstrates that the configured automated checks passed; it does not by itself prove every deployed user journey or every possible model output is correct.

Before final hand-in, the deployed workflow should be exercised in the browser from job creation through review and export. The demonstration recording should show the actual live behavior.

## 11. Security, governance, and limitations

The prototype includes several safeguards: backend-held configuration, opt-in external fetching, source-host restrictions, explicit unverified-source labels, an approval gate before export, and a basic application audit history.

The following limitations must be understood:

- Reviewer identity and role are supplied by the request; the prototype does not yet have authenticated, server-verified role-based access control.
- The approval gate demonstrates workflow logic but is not a substitute for production authorization.
- The audit history is not immutable or tamper-proof.
- The curated corpus is small and in-process; hybrid embedding retrieval is optional and is not a persisted, production-scale vector database.
- CrewAI execution requires a valid backend model credential and `ENABLE_LIVE_LLM_DRAFTING=true`; the deterministic fallback is not a live multi-agent LLM run.
- Live source fetching is optional and fetched content remains unverified until a human checks it.
- The LLM path is optional and disabled by default.
- SQLite is the default database; managed production database operations and migration strategy are future work.
- GitLab merge-request creation is implemented but requires a backend-only project token and project ID; a real external merge request has not yet been verified in this environment. CMS publishing is not integrated.
- The prototype has not been validated for handling confidential unreleased product data in a production environment.

## 12. Future roadmap

A production-oriented next phase should prioritize:

1. Authentication and server-enforced role-based permissions.
2. A maintained documentation corpus with embedding-based retrieval and source freshness controls.
3. Claim-level semantic verification with explicit evidence links and human adjudication.
4. Durable job orchestration, retries, and asynchronous processing for long-running workflows.
5. Managed database infrastructure, migrations, backups, and retention controls.
6. Configuration and live validation of the optional GitLab API integration for branch/merge-request creation behind reviewer approval.
7. More comprehensive security, privacy, and adversarial testing.
8. Evaluation against a reviewed dataset with measured factuality, reviewer rework, latency, and approval-cycle metrics.

## 13. Demonstration plan

The short demonstration should show the real deployed application:

1. Open the frontend and show the application workspace.
2. Load the GitLab 16.0 per-cache fallback-key example.
3. Create or open a content job and inspect its context/evidence.
4. Run the five-stage workflow and show the stage trace.
5. Open the generated draft and explain its source references and quality breakdown.
6. Show a refinement action if available.
7. Demonstrate that export is blocked before approval.
8. Record a reviewer decision and show the approved export preparation.
9. End with the repository and deployed application links.

**Demo video link:** Pending recording and upload. After uploading to Google Drive, set general access to “Anyone with the link” and permission to “Viewer”, then add the share URL here.

## 14. Submission checklist

- [x] Source repository is available.
- [x] Frontend is deployed on Vercel.
- [x] Backend service is configured on Render.
- [x] README and API documentation are included.
- [x] Backend and frontend CI checks are configured.
- [x] Core content-job, context, workflow, review, and export APIs are implemented.
- [x] Source-grounding boundaries and prototype limitations are documented.
- [x] Five-agent CrewAI orchestration and its deterministic fallback are implemented and documented.
- [ ] Confirm Render has deployed the latest submission branch commit; the last deployment observed during the audit was behind the branch head.
- [x] Browser-based end-to-end test against the public Vercel preview: sample scenario loaded, workflow run, six navigation areas opened, export-before-approval blocked, and no browser console or failed-network errors.
- [ ] Verify a live CrewAI/Gemini run on Render; configured credentials alone do not prove a successful model run.
- [x] GitLab backend credentials are configured.
- [ ] Verify a real branch/commit/merge-request transaction against the GitLab project.
- [ ] Record the demonstration video.
- [ ] Upload the video to Google Drive, enable anyone-with-link viewing, and add the URL to the README and this report.

## 15. Conclusion

The AI Content & Documentation Engine demonstrates how a technical content request can move through context preparation, structured drafting, quality checks, human review, and export preparation in one visible workflow. Its central design principle is that AI should accelerate documentation work without hiding evidence gaps or removing human accountability.

The current deliverable is a test-backed prototype with five-agent CrewAI orchestration, an evidence-constrained fallback, and explicit boundaries. A Gemini credential is configured in the deployed backend, but a recent provider request returned HTTP 503 and successful live CrewAI execution remains unverified. GitLab backend credentials are configured, but a real merge-request transaction remains unverified. The last Render deployment observed during the audit used an older commit than the current submission branch; confirm the latest deployment before presenting the preview as running the exact submitted revision. It provides a foundation for a more complete internal content platform, while authentication, persisted large-scale vector indexing, semantic claim verification, durable orchestration, and live GitLab publishing remain future enhancements rather than claimed capabilities.


## 10. Alignment to the supplied GitLab product brief and scoring rubric

The product brief describes a governed content-production platform for release notes, technical documentation, developer blogs, API references, and onboarding guides. The prototype's primary validated journey is release-note preparation for GitLab 16.0 per-cache fallback keys. The intake schema exposes five content types, but the other content types have not each been separately validated against a reviewed gold dataset.

The six named product surfaces are represented in the frontend: Content Intake, Context Builder, Agent Workflow Console, Review-Ready Draft Editor, Style & Knowledge Library, and Publishing Operations Dashboard. The current scope is intentionally a prototype:
- Intake accepts structured metadata, pasted technical text, and source links; generic document/PDF upload and OCR are not implemented.
- The knowledge library is seeded; it does not yet provide a full administrative lifecycle for adding, approving, refreshing, and retiring knowledge assets.
- The editor supports Markdown editing, draft versions, review decisions, and selected-stage refinement; inline section comments and visual side-by-side version comparison are not established.
- The operations endpoint reports basic counts, rework rate, average quality, and audit history; approval-cycle time and complete latency/cost analytics are not yet available.
- The workflow is synchronous in the API process rather than a durable queue-backed job system.
- Reviewer roles are request-supplied rather than authenticated and authorized by a server-side identity provider.

### Exact rubric categories

| Category | Points | Evidence / current boundary |
|---|---:|---|
| Product Understanding & Business Framing | 10 | Business problem, target users, product goal, journeys, and success criteria are documented. No production productivity uplift is claimed. |
| Product Experience | 12 | Six product surfaces are implemented; file upload, inline comments, version diff, and knowledge admin CRUD remain gaps. |
| Backend and API Implementation | 12 | FastAPI job, context, workflow, review, refinement, export, GitLab MR, and metrics endpoints; authentication and durable async processing remain gaps. |
| Multi-Agent AI Workflow | 16 | Five specialist CrewAI agents/tasks and sequential orchestration are implemented; a fresh live deployed CrewAI run still needs proof. |
| Prompt Engineering and Structured Outputs | 10 | Reusable role prompts, style/evidence rules, schemas, and prompt version label exist; a prompt registry and content-type-specific evaluation set are not implemented. |
| Data, Retrieval, and Knowledge Quality | 10 | Curated source corpus, lexical/optional embedding retrieval, source IDs, and evidence gaps exist; persistent vector DB, ingestion/OCR, and freshness automation remain gaps. |
| Reliability, Safety, and Review Governance | 10 | Validation, fallback, heuristic source checks, review gate, export block, audit events, and tests exist; semantic factual verification, authenticated RBAC, and immutable audit are not implemented. |
| Deployment Readiness | 8 | Vercel and Render are configured; final cross-service E2E, latest backend revision, and live CrewAI execution must be reverified. |
| Documentation and Repository Quality | 7 | README, report, architecture/evaluation plan, demo script, coverage matrix, tests, and CI exist; final screenshots and video link remain. |
| Demonstration Quality and Team Collaboration | 5 | Demo script and truthful individual contribution statement exist; the owner must record and share the video. |

The rubric table is an evidence map, not a score prediction. Implementation, automated test success, deployment, and live external integration are separate proof levels. See [docs/assignment_coverage_matrix.md](assignment_coverage_matrix.md) for the detailed pass/fail checklist and final submission gates.
