# GitLab: AI Content & Documentation Engine

A prototype platform for turning engineering inputs into structured, source-referenced GitLab documentation drafts, with a five-stage AI workflow and a human review gate.

## Live application

- **Frontend:** https://gitlab-ai-content-documentation-eng-henna.vercel.app
- **Backend API:** https://gitlab-ai-content-engine-api-kbsz.onrender.com
- **Interactive API documentation:** https://gitlab-ai-content-engine-api-kbsz.onrender.com/docs
- **Demo video:** Add the viewable Google Drive link here before submission.

## 1. Problem and goal

Engineering teams work with merge request summaries, API specifications, release notes, and implementation details. Turning these inputs into consistent technical documentation can take significant manual effort.

This project demonstrates a governed documentation workflow. A user submits technical input, the backend builds a context pack from the supplied input and a small seeded knowledge library, a five-stage pipeline generates and checks a draft, and a human reviewer must approve it before export.

The application is a prototype and should not be represented as a production GitLab integration.

## 2. Main product areas

1. **Content Intake:** Collects title, content type, product area, audience, channel, owner, reviewer, and raw technical input.
2. **Context Builder:** Separates unverified intake statements from curated source-backed facts, identifies missing evidence, and retrieves relevant technical entries from the seeded knowledge library.
3. **Agent Workflow Console:** Displays the five sequential processing stages and their execution trace.
4. **Review-Ready Draft Editor:** Displays and edits generated Markdown, records a review decision, and exposes selective rerun controls.
5. **Style & Knowledge Library:** Displays the seeded style guidance and reference entries.
6. **Publishing Operations Dashboard:** Displays job metrics and the job audit history.

## 3. Five-stage workflow

The backend implements five sequential agent-style stages:

1. **Context Reader:** Organizes the raw input and retrieved references.
2. **Documentation Writer:** Produces a structured Markdown draft.
3. **Technical Reviewer:** Checks the draft against the available context and identifies items requiring human verification.
4. **Tone Optimizer:** Applies editorial and channel-specific writing guidance.
5. **Publishing Coordinator:** Adds document metadata and prepares the output for review/export.

The implementation includes an optional LiteLLM path, but live LLM drafting is disabled by default. Set `ENABLE_LIVE_LLM_DRAFTING=true` and configure a supported model API key to opt in. The default deterministic path uses only curated source-backed facts and avoids turning unsupported intake claims into technical statements.

**Orchestration note:** These stages are implemented as sequential Python methods. The repository does not currently use the CrewAI framework itself.

## 4. Retrieval and source grounding

The current primary retrieval implementation uses lexical Jaccard matching against a small, locally seeded knowledge base in `data/knowledge_seed.py`. Style guides are excluded from technical evidence retrieval. An optional live-source fetcher can retrieve a limited number of supplied official GitLab URLs when `ENABLE_LIVE_SOURCE_FETCH=true`. A relevance score is only a ranking signal; it is not an embedding similarity score, calibrated confidence, or proof that a source supports a claim.

The context pack keeps intake statements separate from curated reference facts. The release-note demo uses official GitLab caching documentation and GitLab 16.0 release notes. Technical statements in the deterministic draft are generated from curated reference facts with source URLs; generic or unrelated style references are not presented as technical evidence.

**Live-source safety:** Live fetching is opt-in and restricted to HTTPS pages on `docs.gitlab.com` and GitLab project paths under `gitlab.com/gitlab-org/`. It uses time and response-size limits, does not follow redirects, and records a content hash and fetch time. Retrieved page text is labelled `candidate_unverified`; it is not silently promoted to verified claims or used as proof of factual support. A human must validate claims against the linked page.\n\n**Current limitations:** The primary knowledge base remains a curated local snapshot and may become stale. Retrieval is lexical, not embedding-based vector RAG. The five workflow stages are sequential Python methods, not CrewAI orchestration. Live fetching does not yet automatically extract and semantically validate claims from arbitrary pages. Reviewers must open official sources and verify current applicability before approval.

## 5. Human review and governance

The API blocks export unless a job has been marked approved. The review endpoint also prevents a request labelled as a content creator from approving their own draft.

**Prototype security limitation:** Reviewer identity and role are supplied in the API request. There is no authentication provider or server-verified identity/role mapping in this version. The approval gate demonstrates workflow logic; it is not production-grade access control.

The audit history records job creation, context generation, workflow execution, review, and export events in the application's database. It is an application audit history, not an immutable or tamper-proof audit log.

## 6. API endpoints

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
| POST | `/api/publish/export` | Export an approved draft |
| GET | `/api/metrics` | Retrieve operational metrics |

Full interactive schemas are available at the backend `/docs` URL.

## 7. Technology

- **Frontend:** Next.js 14, React, TypeScript, Tailwind CSS
- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy
- **LLM integration:** LiteLLM-compatible model calls (optional API key)
- **Persistence:** SQLite by default
- **Tests:** pytest and FastAPI TestClient

## 8. Run locally

### Backend

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env
uvicorn backend.main:app --reload --port 8000
```

Configure a supported model API key in `.env` only if you want to exercise the live LLM path. Set `ENABLE_LIVE_SOURCE_FETCH=true` only when you want the backend to fetch supplied official GitLab URLs. Both live LLM drafting and live source fetching are opt-in. Without them, the application uses the deterministic fallback and curated knowledge snapshot.

### Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000.

If the frontend is running locally, configure its API base URL for the local backend using the project's frontend configuration before starting it.

### Automated tests

From the repository root:

```bash
python -m pytest -v
```

## 9. Known limitations and future work

- Replace keyword-overlap retrieval with tested embedding-based retrieval and a maintained source corpus.
- Add authenticated users and server-side role authorization.
- Add live source retrieval and claim-to-source entailment checks; the current curated reference snapshot is not a live verifier.\n- Expand adversarial tests for unsupported content and run the live end-to-end workflow against the deployed services.
- Use production database migrations and persistent managed storage.
- Add GitLab OAuth/API integration for real merge request creation; the current export prepares a payload and does not create a live GitLab merge request.
- Calculate all dashboard measurements from observed execution data and label unavailable measurements clearly.
- Add a recorded end-to-end demonstration and screenshots to the submission.

## 10. Demonstration checklist

1. Open the deployed application and confirm the backend is reachable.
2. Load one of the supplied demo scenarios.
3. Create a content job and inspect its context pack.
4. Run the five-stage workflow and inspect the execution trace.
5. Review the generated draft and its citations and verification flags.
6. Try a selective stage rerun.
7. Confirm export is blocked before approval.
8. Record a review decision and confirm the approved export path.
9. Include screenshots and a viewable demo video link with the submission.

## 11. Project contribution

Describe each team member's actual work accurately in the submission. Do not claim independent authorship, implementation, or testing of work that was completed by someone else. A useful contribution statement should identify the parts personally reviewed, changed, tested, documented, or demonstrated.
