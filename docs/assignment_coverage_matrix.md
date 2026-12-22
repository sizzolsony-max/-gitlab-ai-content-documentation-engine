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
| Render latest deployment observed during audit | Live commit `a6784af99e94d9eda034cbcc85788538dde1dc83` on `submission/crewai-multi-agent`; it matches the PR #13 base, not the unmerged improvement branch |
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


## Exact Applied GenAI evaluation-rubric checklist (100 points)

This section follows the nine categories and point allocations in the supplied assignment brief. A checkbox is marked complete only when the repository or a live verification provides evidence; implemented code alone is not treated as proof of a successful deployed run.

| Rubric category | Points | Evidence in this project | Submission status / remaining proof |
|---|---:|---|---|
| Product Understanding & Business Framing | 10 | README and final report describe the engineering-documentation problem, documentation owners/reviewers, target workflow, and business value. | [x] Product framing documented. [ ] Make target user, success criteria, and measurable impact explicit in the opening README section. |
| System Architecture & Workflow Design | 15 | Architecture diagram covers Next.js, FastAPI, SQLAlchemy, retrieval, five CrewAI specialists, evaluator, human review, and export. Trade-offs and trust boundaries are documented. | [x] Architecture documented. [ ] Ensure deployed frontend and backend revisions are the intended submission revisions. |
| AI Workflow Implementation | 20 | Five sequential CrewAI agents/tasks, specialist prompts, evidence-bounded drafting, deterministic fallback, review gate, and workflow trace. | [x] Workflow implementation and fallback documented. [ ] Verify a fresh deployed run reports `crewai_sequential_multi_agent`; a fallback run does not prove live CrewAI execution. |
| Data Handling, Retrieval & Tool Use | 15 | Structured intake, curated GitLab knowledge corpus, hybrid lexical/optional embedding retrieval, evidence-gap labels, optional official-source fetcher, and GitLab publisher. | [x] Retrieval/data/tool code and tests documented. [ ] Show retrieved evidence in the demo. [ ] Verify a real GitLab branch/commit/MR only if the live integration is claimed. |
| Backend/API & Engineering Quality | 10 | FastAPI routes, Pydantic schemas, SQLAlchemy persistence, environment-based configuration, CORS allowlist, pytest, and frontend build workflow. | [x] Core API and automated test/build setup implemented. [ ] Obtain passing CI for the current PR head and verify the new evaluation route after merge/deploy. |
| Product Demo Functionality | 10 | Deployed Next.js frontend and Render API; documented end-to-end scenario and demo script. | [ ] Verify the exact submission frontend preview is READY and successfully calls the deployed backend. [ ] Record one complete realistic workflow from intake through approved export. |
| Evaluation, Reliability & Safety | 10 | Heuristic quality metrics, source-anchor/citation checks, risk flags, unknown-citation handling, fallback behavior, human approval, and regression tests. | [x] Basic evaluation and guardrails implemented. [ ] Re-score the manually edited saved draft using the safe evaluation endpoint after PR #13 is merged/deployed. [ ] Explain that the score is heuristic, not semantic fact verification. |
| Documentation & Deployment Readiness | 5 | README, architecture/evaluation plan, final report, coverage matrix, API docs, and demo script. | [x] Documentation set exists. [ ] Correct the README frontend URL to the verified submission deployment. [ ] Add screenshots and the final Google Drive video link. |
| Team Contribution & Presentation Quality | 5 | Repository history and the planned walkthrough provide presentation evidence. | [ ] Add a truthful contribution statement (individual or team, naming actual responsibilities). [ ] Include clear product walkthrough and deployed links in the video. |

### Final submission gates

- [ ] GitHub repository opens and the submission branch is clearly identified.
- [ ] Vercel frontend preview for the final submitted commit is READY.
- [ ] The frontend can complete requests against the live Render backend without CORS/network errors.
- [ ] Render health endpoint and Swagger docs load.
- [ ] A new realistic job completes intake, context retrieval, workflow, draft inspection, review, and Markdown export.
- [ ] The run mode is recorded accurately: live CrewAI only if metadata confirms it; otherwise disclose deterministic fallback.
- [ ] Export is blocked before approval and succeeds after approval.
- [ ] The current manually edited draft can be evaluated without changing its Markdown or workflow status (after PR #13 is merged/deployed).
- [ ] README includes the correct live link, screenshots, environment setup, API details, evaluation, limitations, and contribution statement.
- [ ] Demo video is uploaded to Google Drive with “Anyone with the link” set to Viewer.
- [ ] Final submission contains the repository, live demo, and video URLs.

**Important:** This checklist is an evidence map, not a predicted mark. Do not claim all 100 points or mark a live integration as verified until the corresponding proof exists.
