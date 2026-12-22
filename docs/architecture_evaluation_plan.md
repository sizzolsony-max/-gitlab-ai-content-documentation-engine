# Architecture, Evaluation Plan, and Evidence

## 1. System architecture

The prototype uses a Next.js client, a FastAPI service, a SQLAlchemy persistence layer, a curated local knowledge corpus, and a five-agent CrewAI orchestration layer. CrewAI live execution is opt-in and requires a backend model credential; a deterministic evidence-constrained fallback remains available when live execution is disabled or unavailable.

```mermaid
flowchart TD
    U[Documentation owner] --> FE[Next.js web application]
    FE --> API[FastAPI REST API]
    API --> DB[(SQLite / SQLAlchemy)]
    API --> CTX[Context builder]
    CTX --> RET[Hybrid retriever]
    RET --> KB[Curated GitLab knowledge seed]
    CTX --> EVID[Evidence and gap labels]
    EVID --> WF[CrewAI sequential Crew]
    WF --> CR[Context Reader]
    CR --> DW[Documentation Writer]
    DW --> TR[Technical Reviewer]
    TR --> TO[Tone Optimizer]
    TO --> PC[Publishing Coordinator]
    PC --> EV[Heuristic quality evaluator]
    EV --> REVIEW[Human review and approval gate]
    REVIEW --> EXP[Approved Markdown / export payload]
    LLM[Optional LiteLLM provider] -. opt-in .-> WF
    WEB[Optional official-source fetcher] -. candidate evidence only .-> CTX
```

## 2. Data and trust boundaries

| Input class | How it is used | Trust treatment |
|---|---|---|
| User intake text | Request intent, scope, audience, and reviewer instructions | Unverified; never promoted to technical fact by itself |
| Curated knowledge entry | Candidate source excerpt and explicitly recorded claims | Source-backed snapshot; reviewer must open the source and check applicability/freshness |
| Retrieved relevance score | Ranks candidate references | Ranking signal only; not a confidence score or proof of entailment |
| Live-fetched official page | Optional source material with URL, fetch timestamp, and content hash | Candidate/unverified evidence until human validation |
| Style guide | Editorial rules and terminology | May guide tone; must not be cited as technical evidence |
| LLM output | Drafting and editing when explicitly enabled | Untrusted generated text; must pass evaluation and human review |

## 3. Workflow and API mapping

| Step | API | Expected result |
|---|---|---|
| Create a content request | `POST /api/content-jobs` | Persistent job in intake state |
| Build context | `POST /api/context-pack` | Retrieved references, separated intake statements, and evidence gaps |
| Run workflow | `POST /api/agent-workflow/run` | Versioned Markdown draft and five-stage trace |
| Inspect job | `GET /api/content-jobs/{job_id}` | Current state, context, draft, versions, review history, and audit events |
| Refine draft | `POST /api/drafts/{job_id}/refine` | Updated draft and refreshed heuristic metrics |
| Review | `POST /api/drafts/{job_id}/review` | Approval, rejection, or change request recorded |
| Export | `POST /api/publish/export` | Markdown/CMS export payload only after approval |\n| GitLab publish | `POST /api/publish/gitlab-mr` | Create branch, commit the approved file, and open a merge request when backend credentials are configured |

The live workflow instantiates five specialist CrewAI `Agent` objects, five dependent `Task` objects, and a `Crew` configured with `Process.sequential`. Each task receives prior task context and the same bounded evidence pack. The orchestration is local to the API process, not a distributed job service. Live LLM calls are opt-in and require a backend provider credential plus at least one curated verified fact. Evidence gaps remain visible review flags and prevent the hallucination guard from passing. Provider calls use a bounded timeout/retry and fall back to deterministic grounded synthesis on failure. The fallback path is explicitly labelled and is not counted as a CrewAI run.

## 4. Evaluation signals

The current evaluator calculates transparent draft-readiness signals:

- **Citation completeness:** proportion of required curated source IDs appearing in the draft.
- **Source-grounding coverage:** proportion of curated claims with a close lexical match on a line containing that claim's source ID.
- **Structure:** checks for headings and a code block or numbered steps.
- **Risk deductions:** subtracts five points per unresolved risk, capped at twenty points; unknown source IDs receive an additional ten-point deduction each, capped at twenty points.
- **Citation integrity:** flags source IDs that are not present in the retrieved evidence set (apart from the explicit `[SRC-INPUT]` marker).
- **Hallucination guard:** returns `PASSED` only when at least one curated claim exists, every curated claim is lexically present with its source anchor, no unknown source IDs are cited, and no unresolved risk flags remain.

The combined score is a review-prioritization heuristic. It is not a factuality probability, semantic entailment model, or substitute for source inspection. A high score never auto-approves a draft.

## 5. Regression and acceptance test matrix

| Scenario | Expected behavior | Evidence status |
|---|---|---|
| Curated claim appears with matching source anchor | Citation and lexical grounding coverage are complete | Automated evaluator regression test added |
| Prompt input contains quoted instructions or retrieved text | Prompts treat source contents as untrusted data and preserve evidence rules | Prompt constraints updated; manual adversarial demo recommended |
| Curated claim appears without source anchor | Citation and grounding coverage fail; human verification required | Automated evaluator regression test added |
| Unresolved risk is present | Score is reduced and guard requires human verification | Automated evaluator regression test added |
| Draft cites a source ID absent from retrieved evidence | Unknown citation is reported, penalized, and guard requires human verification | Automated evaluator regression test added |
| Release-note query includes the seeded caching documentation | Relevant technical sources are retrieved; style guides are excluded | Automated retrieval regression test added |
| Optional embedding provider raises an error | Retrieval falls back to lexical ranking without failing the request | Automated retrieval fallback regression test added |
| No curated evidence is retrieved | Technical assertions are withheld and evidence gaps are shown | Implemented in context builder; include in manual demo |
| User supplies unsupported numeric/version claims | Claims remain unverified and a verification gap is recorded | Implemented by context gap rules; manual scenario required |
| Optional embedding provider fails | Retriever falls back to lexical ranking | Implemented; provider-failure test should be run with a mocked provider |
| Optional live LLM provider fails | Workflow falls back to deterministic grounded synthesis | Automated mocked-provider regression test added |
| Curated evidence exists but context contains unresolved review gaps | Live drafting may proceed, but the gap remains visible and the guard requires human verification | Automated regression test added |
| Creator attempts self-approval | API rejects the approval attempt for the creator role | Implemented; identity is not authenticated by the prototype |
| Export is attempted before approval | API blocks export | Implemented; verify in the live demo |
| Approved draft is exported | Markdown/export payload is prepared | Implemented; automated API test covers approval-gated export in the core workflow |\n| Approved draft is sent to GitLab | New documentation branch, commit, and merge request are created | GitLab publisher unit tests mock project, branch, commit, and MR API responses; live credentials still required for a real external MR |

### Automated checks

The GitHub Actions workflow runs:

1. Backend pytest suite.
2. Frontend Next.js production build.

The submission branch adds evaluator regression tests for source-anchor matching, missing source anchors, risk deductions, unknown citation IDs, retrieval relevance, embedding fallback, live-LLM eligibility with review gaps, provider-failure fallback, and construction of five CrewAI agents/tasks in a sequential crew. A passing build or test suite verifies only the paths covered by those checks; it does not prove semantic factual accuracy or every deployed end-to-end journey.

## 6. Security, reliability, and operational limits

- Browser origins are restricted through a configurable CORS allowlist; do not use credentialed wildcard CORS.
- Provider credentials belong only in backend environment variables, never in frontend code or committed files.
- External source fetching and live LLM generation are opt-in.
- The review API accepts reviewer name and role from the request. Without an authentication provider and server-verified role mapping, this is a workflow demonstration—not production-grade RBAC.
- The application audit history is mutable application data, not an immutable compliance log.
- SQLite is the default persistence layer; a persistent managed database and migration strategy are future work.
- Optional GitLab publishing requires a least-privilege `GITLAB_TOKEN` and `GITLAB_PROJECT_ID` in backend environment variables. It creates a branch, commits the document, and opens a merge request; it never merges automatically. Without credentials, the feature returns a configuration error and Markdown export remains available.
- Semantic claim verification, source freshness automation, latency/cost benchmarking, and a reviewed gold evaluation dataset remain future work.

## 7. Final demonstration acceptance checklist

- [ ] Load the per-cache fallback-key release-note scenario.
- [ ] Create a job and show the generated job identifier.
- [ ] Inspect retrieved sources and distinguish curated facts from unverified intake.
- [ ] Run the five-stage workflow and inspect stage trace.
- [ ] Inspect Markdown, source links, reviewer questions, and quality breakdown.
- [ ] Attempt export before approval and show the approval gate.
- [ ] Record a review decision and prepare the approved Markdown export.
- [ ] Show one unsupported-input scenario and explain why it requires human verification.
- [ ] Record the deployed application and upload the video to Google Drive.
