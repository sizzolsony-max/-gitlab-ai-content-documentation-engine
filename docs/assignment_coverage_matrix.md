# Applied GenAI Assignment Coverage Matrix

This matrix maps the project deliverables to the implementation and evidence in this repository. It distinguishes implemented code, automated checks, deployed checks, and items that still require a live external validation.

## Assignment coverage

| Requirement area | Project implementation | Evidence / status |
|---|---|---|
| Problem framing and product value | Technical documentation preparation and review workflow for engineering teams | README and final project report |
| Working application | Next.js frontend with six product areas | Deployed preview; earlier browser E2E recorded in project notes |
| Content intake | Structured content request, audience, channel, owner/reviewer, source links, raw input | Implemented |
| Context preparation / RAG | Curated GitLab knowledge set, hybrid lexical + optional embedding retrieval, evidence gaps | Implemented; small local corpus, not a production vector database |
| Multi-agent architecture | Five specialist CrewAI agents and five dependent tasks in sequential orchestration | Implemented and covered by automated construction/regression tests |
| Prompt engineering | Versioned specialist prompts, GitLab editorial rules, evidence boundaries, prompt-injection handling | Implemented in `ai/prompts.py` |
| Technical content generation | Structured Markdown generation with source references and metadata | Implemented; live Gemini execution still requires a successful deployed run |
| Human review | Review decisions, refinement controls, mandatory approval before export | Implemented; reviewer identity/role is not authenticated server-side |
| Evaluation | Citation coverage, source-anchor lexical coverage, structural checks, risk deductions, unknown-citation checks | Implemented as heuristics; not semantic fact verification |
| Tool / platform integration | Optional official GitLab source fetch and GitLab branch/commit/MR publisher | Code and mocked tests implemented; live external MR not verified |
| Backend and APIs | FastAPI endpoints for jobs, context, workflow, review, refinement, export, metrics, GitLab MR | Implemented; interactive schema at deployed API docs |
| Persistence | SQLAlchemy with SQLite default | Implemented; managed production database/migrations are future work |
| Testing | Backend pytest suite and frontend production build in GitHub Actions | Latest recorded CI run passed both jobs |
| Deployment | Vercel frontend and Render backend | Both configured; Render must be checked against the latest branch commit |
| Documentation | README, final report, architecture/evaluation plan, demo script, this matrix | Included |
| Demo recording | User-recorded walkthrough and shareable Google Drive link | Submission owner must record/upload and add link |

## Architecture and workflow evidence

- Five stages: Context Reader, Documentation Writer, Technical Reviewer, Tone Optimizer, Publishing Coordinator.
- Live path: CrewAI `Agent`, `Task`, and sequential `Crew`.
- Safe fallback: deterministic evidence-constrained synthesis when live model execution is disabled or the provider fails. This fallback must not be described as a successful live CrewAI run.
- Retrieval: curated source entries; optional embedding ranking plus lexical matching; style guidance is excluded from technical evidence.
- Safety: user input and fetched web pages remain unverified; citations must refer to retrieved evidence; export is blocked until human approval.

## Current verification record

| Check | Result |
|---|---|
| GitHub Actions run `50877629124` for commit `8c443685c729d641bbfd1d4951d871766ba21a05` | Passed: backend tests and frontend build |
| Pull request #12 | Open, mergeable, not merged |
| Render service branch | `submission/crewai-multi-agent` |
| Render latest deployment observed during audit | Live commit `816a34c1d4961ff156f9dbe33548e5fa90969089`, older than the submission head |
| Live CrewAI/Gemini execution | Not verified; a previous provider attempt returned HTTP 503 and used fallback |
| Actual GitLab branch/commit/merge-request transaction | Not verified; publisher tests mock GitLab API responses |
| Demo video | Pending user recording and Google Drive sharing |

## Honest limitations to disclose

1. Live Gemini/CrewAI execution is not confirmed until a fresh job reports `crewai_sequential_multi_agent`.
2. GitLab publishing is implemented but an actual external branch, commit, and merge request have not been confirmed.
3. The reviewer identity and role are request-supplied, not authenticated; this is not production RBAC.
4. The evaluator uses lexical/source-anchor heuristics, not semantic entailment or a factuality probability.
5. The knowledge corpus is a small curated local set; embedding retrieval is optional and not a persistent vector database.
6. SQLite is the default; managed database operations, migrations, and durable asynchronous orchestration are future work.
7. The demo video and its public-viewer Google Drive URL must be added by the project owner.

## Submission links

- Repository: https://github.com/sizzolsony-max/-gitlab-ai-content-documentation-engine/tree/submission/crewai-multi-agent
- Pull request: https://github.com/sizzolsony-max/-gitlab-ai-content-documentation-engine/pull/12
- Frontend: https://gitlab-ai-content-documentation-engine-pc41cs1kl.vercel.app
- Backend health: https://gitlab-ai-content-engine-crewai-preview.onrender.com/api/health
- API documentation: https://gitlab-ai-content-engine-crewai-preview.onrender.com/docs
- CI run: https://github.com/sizzolsony-max/-gitlab-ai-content-documentation-engine/actions/runs/50877629124
