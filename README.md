# GitLab: AI Content & Documentation Engine

A deployed prototype for turning engineering inputs into structured, source-referenced documentation drafts through a five-stage workflow, transparent quality checks, and a human approval gate.

## Live application

- **Frontend:** https://gitlab-ai-content-documentation-eng-henna.vercel.app
- **Backend API:** https://gitlab-ai-content-engine-api-kbsz.onrender.com
- **Interactive API documentation:** https://gitlab-ai-content-engine-api-kbsz.onrender.com/docs
- **Final project report:** [docs/final_project_report.md](docs/final_project_report.md)
- **Demo video:** Pending — add the viewable Google Drive link before final submission.

## Project overview

Engineering teams receive technical context in different forms, including release notes, issue descriptions, API changes, product briefs, and implementation notes. Turning this material into consistent documentation requires context gathering, drafting, technical checks, editorial refinement, and approval.

This project demonstrates a governed workflow for preparing technical content. A user creates a content job, reviews a context package assembled from the supplied input and a curated knowledge set, runs the five-stage workflow, inspects the draft and quality signals, records a human review decision, and prepares an approved draft for export.

The application includes read-only GitLab project integration: add a GitLab project URL during intake to fetch recent commits and merge requests into the context package and draft. Public projects work without credentials; private projects require a backend-only `GITLAB_TOKEN`. Repository activity is labelled as contributor-written context and is not promoted to verified technical facts. The application does not create or merge GitLab merge requests.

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

**Implementation note:** These stages are sequential Python methods. The project does not currently use the CrewAI framework.

Live LLM drafting is optional and disabled by default. To enable it, set `ENABLE_LIVE_LLM_DRAFTING=true` and configure a supported model API key on the backend. The default demonstration path is deterministic and uses curated source-backed facts.

## Retrieval and source grounding

The retriever supports **hybrid lexical + embedding search** over the curated local knowledge base in `data/knowledge_seed.py`. It combines embedding similarity (65%) with lexical Jaccard overlap (35%), preserving exact technical identifiers while improving retrieval for paraphrased queries. Style guidance remains excluded from technical evidence retrieval.

Semantic mode is opt-in: set `ENABLE_SEMANTIC_RETRIEVAL=true`, provide `GEMINI_API_KEY`, and configure `EMBEDDING_MODEL` (default `gemini/text-embedding-004`). If the embedding provider is unavailable, retrieval safely falls back to lexical matching. Embedding relevance is a ranking signal only—not proof that a source supports a claim. The corpus is still a small curated set, not a live vector database.

The release-note demo uses official GitLab caching documentation and GitLab 16.0 release-note references for per-cache fallback keys. User-provided intake statements are not automatically promoted to verified technical facts.

### Live GitLab project context\n\nAdd a project URL (for example, `https://gitlab.com/group/project`) in the Content Intake form. The backend fetches project metadata, up to eight recent commits, and up to eight recently updated merge requests through the GitLab REST API. Only HTTPS URLs on the configured GitLab host are accepted. Public projects need no token. For private projects, set `GITLAB_TOKEN` as a secret environment variable on the backend with read access to the project. Never put the token in frontend code.\n\nCommit messages and merge-request titles are contributor-written metadata; the workflow labels them as review context, not independently verified technical facts. Inspect actual diffs and approved specifications before publishing.\n\nOptional backend variables:\n\n```env\nGITLAB_URL=https://gitlab.com\nGITLAB_TOKEN=\n```\n\n### Optional live source fetching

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
| POST | `/api/drafts/{job_id}/refine` | Rerun a supported stage |
| POST | `/api/publish/export` | Prepare an approved draft for export |
| GET | `/api/metrics` | Retrieve operational metrics |

Full interactive schemas are available at the backend [API docs](https://gitlab-ai-content-engine-api-kbsz.onrender.com/docs).

## Technology stack

- **Frontend:** Next.js 14, React, TypeScript, Tailwind CSS
- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy
- **LLM integration:** Optional LiteLLM-compatible model calls
- **Retrieval:** Optional hybrid embedding similarity + lexical Jaccard matching over curated local knowledge; lexical fallback
- **Persistence:** SQLite by default
- **Tests:** pytest and FastAPI TestClient
- **CI:** GitHub Actions for backend tests and frontend production build
- **Hosting:** Vercel frontend and Render backend

## Run locally

### Backend

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env
uvicorn backend.main:app --reload --port 8000
```

Live LLM drafting and live source fetching are both opt-in. Configure the relevant environment variables and backend credentials only when you want to test those paths.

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
- Add write-enabled GitLab integration for creating a branch and merge request after explicit human approval; current integration is read-only.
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
- [x] Frontend production deployment is available.
- [x] Backend service is configured on Render.
- [x] README, final project report, and API documentation are included.
- [x] Automated backend/frontend CI checks are configured.
- [x] Latest backend deployment to Render completed successfully.
- [ ] Complete a browser-based end-to-end test against the deployed frontend and backend.
- [ ] Record and upload the demo video to Google Drive.
- [ ] Add the viewable Google Drive URL above.

## Contribution statement

This is an individual project completed by the project owner. The project owner independently handled the project planning, implementation, integration, testing, documentation, deployment coordination, and demonstration preparation. No team contribution is being claimed.
