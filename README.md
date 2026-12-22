# GitLab: AI Content & Documentation Engine

A deployed AI documentation workflow that uses five specialist CrewAI agents to turn engineering inputs into structured, source-referenced drafts, with transparent quality checks and a mandatory human approval gate.

## Live application

- **Frontend:** https://gitlab-ai-content-documenta-git-c538c6-sizzolsony-maxs-projects.vercel.app
- **Backend API:** https://gitlab-ai-content-engine-crewai-preview.onrender.com
- **Interactive API documentation:** https://gitlab-ai-content-engine-crewai-preview.onrender.com/docs
- **Final project report:** [docs/final_project_report.md](docs/final_project_report.md)
- **Assignment coverage matrix (GitLab product brief and exact 100-point rubric):** [docs/assignment_coverage_matrix.md](docs/assignment_coverage_matrix.md)
- **Architecture and evaluation plan:** [docs/architecture_evaluation_plan.md](docs/architecture_evaluation_plan.md)
- **Timed submission demo script:** [docs/demo_script.md](docs/demo_script.md)
- **Demo video:** Pending — add the viewable Google Drive link before final submission.

## Project overview

Engineering teams receive technical context in different forms, including release notes, issue descriptions, API changes, product briefs, and implementation notes. Turning this material into consistent documentation requires context gathering, drafting, technical checks, editorial refinement, and approval.

This project demonstrates a governed workflow for preparing technical content. A user creates a content job, reviews a context package assembled from the supplied input and a curated knowledge set, runs the five-stage workflow, inspects the draft and quality signals, records a human review decision, and prepares an approved draft for export.

The application includes an optional GitLab publishing integration that creates a documentation branch, commits the approved Markdown file, and opens a merge request when backend GitLab credentials are configured. Without those credentials, Markdown export remains available.

## Product areas

1. **Content Intake:** Collects title, content type, product area, audience, channel, owner/reviewer details, and technical input.
2. **Context Builder:** Separates unverified intake statements from curated source-backed facts, retrieves relevant knowledge entries, and identifies missing evidence.
3. **Workflow Console:** Displays the five sequential processing stages and their execution trace.
4. **Draft Editor:** Displays and edits generated Markdown, source references, quality flags, review status, and refinement controls.
5. **Style & Knowledge Library:** Exposes seeded style guidance and reference entries.
6. **Operations Dashboard:** Displays content-job metrics and application audit history.

## Five-stage workflow

1. **Context Reader:** Organizes the input and retrieved references.
2. **Documentation Writer:** Produces a structured Markdown draft.
3. **Technical Reviewer:** Checks the draft against available context and flags claims requiring human verification.
4. **Tone Optimizer:** Applies editorial and audience-specific writing guidance.
5. **Publishing Coordinator:** Adds metadata and prepares the review/export handoff.

**Orchestration:** When live LLM drafting is enabled and a backend provider key is configured, the five specialists are instantiated as real CrewAI `Agent` objects and run as a `Crew` with `Process.sequential`. Their outputs are chained through task context. If live model execution is disabled or the provider fails, the application uses a deterministic, evidence-constrained fallback and records that mode explicitly; the fallback is not represented as a CrewAI execution.

CrewAI live orchestration is opt-in so deployments without a model credential remain usable. To activate the five-agent CrewAI path, set `ENABLE_LIVE_LLM_DRAFTING=true`, configure `GEMINI_API_KEY` on the backend, and set `MODEL_NAME` to a supported provider model. The default model is `gemini/gemini-3.5-flash-lite` (override with `MODEL_NAME` when needed). The crew runs five specialist agents—Context Reader, Documentation Writer, Technical Reviewer, Tone Optimizer, and Publishing Coordinator—in a sequential process. Evidence gaps remain visible and require human verification. Provider calls have a 45-second timeout and one retry. If a call fails, the system records a fallback event and runs deterministic grounded synthesis. Never place provider or GitLab keys in frontend variables or commit them.

## Retrieval and source grounding

The retriever supports **hybrid lexical + embedding search** over the curated local knowledge base in `data/knowledge_seed.py`. It combines embedding similarity (65%) with lexical Jaccard overlap (35%), preserving exact technical identifiers while improving retrieval for paraphrased queries. Style guidance remains excluded from technical evidence retrieval.

Semantic mode is opt-in: set `ENABLE_SEMANTIC_RETRIEVAL=true`, provide `GEMINI_API_KEY`, and configure `EMBEDDING_MODEL` (default `gemini/text-embedding-004`). If the embedding provider is unavailable, retrieval safely falls back to lexical matching. Embedding relevance is a ranking signal only—not proof that a source supports a claim. The corpus is still a small curated set, not a live vector database.

The release-note demo uses official GitLab caching documentation and GitLab 16.0 release-note references for per-cache fallback keys. User-provided intake statements are not automatically promoted to verified technical facts.

### Optional live source fetching

The repository includes an opt-in fetcher controlled by `ENABLE_LIVE_SOURCE_FETCH` (default: `false`). When enabled, it restricts requests to HTTPS pages on approved GitLab documentation/project hosts, applies timeout and response-size limits, does not follow redirects, and records a content hash and fetch time.

Fetched page text is labelled `candidate_unverified`. It is not automatically promoted to verified claims. A human reviewer must validate the linked source and confirm that it supports the draft.

## Quality evaluation and human review

The evaluator exposes a draft-readiness breakdown, including supported-claim coverage, required-source citation coverage, risk deductions, and a hallucination-guard status. These are transparent heuristics for review prioritization. They are not a probability of factual correctness, and lexical overlap does not prove semantic entailment.

The API blocks export unless a job has been approved. Reviewer identity and role are currently supplied in the API request; there is no authentication provider or server-verified role mapping. The approval gate demonstrates workflow logic but is not production-grade access control. The application audit history is not immutable or tamper-proof.

## API endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Service health |
| GET | `/api/knowledge` | Seeded knowledge and demo scenarios |
| GET | `/api/content-jobs` | List content jobs |
| POST | `/api/content-jobs` | Create a content job |
| POST | `/api/context-pack` | Build the context pack |
| POST | `/api/agent-workflow/run` | Run the five-stage pipeline |
| GET | `/api/content-jobs/{job_id}` | Retrieve a job |
| POST | `/api/drafts/{job_id}/review` | Record a review decision |
| POST | `/api/drafts/{job_id}/evaluate` | Re-evaluate the saved draft without changing its Markdown or workflow status (available after PR #13 is merged and deployed) |
| POST | `/api/drafts/{job_id}/refine` | Rerun a supported stage |
| POST | `/api/publish/export` | Prepare an approved draft for Markdown/CMS export |
| POST | `/api/publish/gitlab-mr` | Create a GitLab branch, commit the approved document, and open a merge request (requires backend GitLab credentials) |
| GET | `/api/metrics` | Retrieve operational metrics |

Full interactive schemas are available at the backend [API docs](https://gitlab-ai-content-engine-crewai-preview.onrender.com/docs).

## Technology stack

- **Frontend:** Next.js 14, React, TypeScript, Tailwind CSS
- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy
- **AI orchestration:** CrewAI agents, tasks, and sequential Crew; LiteLLM-compatible Gemini model integration
- **Retrieval:** Optional hybrid embedding similarity + lexical Jaccard matching over curated local knowledge; lexical fallback
- **Persistence:** SQLite by default
- **Tests:** pytest and FastAPI TestClient
- **CI:** GitHub Actions for backend tests and frontend production build
- **Hosting:** Vercel frontend and Render backend


## Deployment configuration and browser security

The frontend API endpoint is configurable at build time with `NEXT_PUBLIC_API_BASE_URL`; if it is not set, the deployed Render API URL above is used. The backend browser-origin allowlist is configured with `FRONTEND_ORIGINS` as a comma-separated list (for example, the production Vercel origin and `http://localhost:3000`). GitLab publishing uses backend-only `GITLAB_TOKEN`, `GITLAB_PROJECT_ID`, and optional `GITLAB_API_URL` / `GITLAB_TARGET_BRANCH` variables. Use a project access token with the `api` scope and the minimum project role that can create branches and merge requests; store it only in Render's backend environment. The API does not enable credentialed wildcard CORS. Add a Vercel preview origin explicitly when testing a preview against the shared backend; do not broaden the allowlist to `*`.

## Run locally

### Backend

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env
uvicorn backend.main:app --reload --port 8000
```

Live LLM drafting and live source fetching are opt-in. The Render backend has a Gemini credential configured, but a successful live CrewAI/Gemini execution is not yet verified; a recent provider attempt returned HTTP 503 and the application correctly fell back to grounded synthesis. Verify that a fresh job reports `crewai_sequential_multi_agent` (not `grounded_pipeline`) before claiming live model execution. GitLab backend credentials are configured, but actual branch/commit/merge-request creation remains unverified. Never put these secrets in the frontend or repository.

### Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000 and configure the frontend API base URL for the local backend if required by the environment.

### Automated tests

From the repository root:

```bash
python -m pytest -v
```

## Known limitations and future work

- Add authenticated users and server-side role authorization.
- Expand the hybrid retriever into a maintained, persisted vector index with corpus refresh and retrieval-quality benchmarks.
- Add claim-level semantic verification and source freshness checks.
- Add durable asynchronous orchestration, retries, and recovery.
- Move to managed database infrastructure with migrations, backups, and retention controls.
- Configure the optional GitLab publishing integration with a least-privilege project token and project ID; the integration creates a branch and merge request but never merges automatically.
- Expand security, privacy, and adversarial testing.
- Measure reviewer rework, factuality, latency, and approval-cycle time on a reviewed evaluation set.

## Demonstration checklist

1. Open the deployed application.
2. Load the GitLab 16.0 per-cache fallback-key example.
3. Create or open a content job and inspect its context/evidence.
4. Run the five-stage workflow and inspect the execution trace.
5. Review the generated draft, citations, and quality breakdown.
6. Try a refinement action.
7. Confirm export is blocked before approval.
8. Record a reviewer decision and show approved export preparation.

## Final submission status

- [x] Source repository is available.
- [x] Public Vercel preview deployment is available; production deployment has not been changed.
- [x] Backend service is configured on Render.
- [x] README, final project report, architecture/evaluation plan, timed demo script, API documentation, and project-specific rubric matrix are included.
- [x] Automated backend/frontend CI checks are configured; earlier PR #13 CI run 51020713995 passed, and the latest documentation-aligned commit is undergoing CI run 51024773804.
- [x] Regression tests cover live-LLM eligibility, provider-failure fallback, and five-agent CrewAI construction.
- [ ] Confirm that Render has deployed the final merged submission branch commit.
- [x] Browser-based end-to-end test against the public preview: sample scenario loaded, job created, workflow run, all six navigation areas opened, export-before-approval blocked, and no browser console or failed-network errors.
- [ ] Verify a fresh live CrewAI/Gemini run on Render; a configured key alone does not prove a successful model run.
- [x] Backend GitLab credentials are configured in Render (secret values are not exposed).
- [ ] Verify an actual branch/commit/merge-request transaction against the GitLab project.

## Contribution statement

This is an individual project completed by the project owner. The project owner independently handled project planning, implementation, integration, testing, documentation, deployment coordination, and demonstration preparation. No team contribution is being claimed.
