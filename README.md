# GitLab: AI Content & Documentation Engine

> **A governed multi-agent content production platform that transforms merge request diffs, API specifications, and engineering notes into source-grounded, review-ready GitLab documentation, release notes, and developer blogs.**

---

## Live Links & Submission Artifacts
- **Live Working Web Application:** `https://vercel.app` *(Update after Vercel deploy)*
- **Live Backend API & Swagger Docs:** `https://onrender.com` *(Update after Render deploy)*
- **Demo Video Walkthrough (Google Drive):** `https://google.com` *(Set to Anyone with the link can view)*

---

## 1. Business Problem & Product Goal
GitLab ships product capabilities at high release velocity across DevSecOps, CI/CD, Code Review, and GitLab Duo. When technical documentation, release notes, and API references lag behind engineering commits, adoption slows and support load rises.

**Product Goal:** Build a governed AI content operations engine—not an unconstrained chatbot—that ingests raw technical context, retrieves GitLab Pajamas style rules and reference docs, orchestrates 5 specialized AI agents, enforces human-in-the-loop approval gates, and exports merge-request-ready Markdown.

---

## 2. System Architecture & 5-Agent Workflow

~~~text
[Technical Inputs: MR Diffs / API Specs / Release Notes]
                       │
                       ▼
      ┌─────────────────────────────────┐
      │   1. Context Builder (RAG)      │ ◄── GitLab Style Guides & Docs
      └────────────────┬────────────────┘
                       ▼
      ┌─────────────────────────────────┐
      │   5-Agent Sequential Pipeline   │
      │  1. Context Reader Agent        │
      │  2. Documentation Writer Agent  │
      │  3. Technical Reviewer Agent    │
      │  4. Tone Optimizer Agent        │
      │  5. Publishing Coordinator      │
      └────────────────┬────────────────┘
                       ▼
      ┌─────────────────────────────────┐
      │  Human Review & RBAC Gate       │ ──► Blocks Export Until Approved
      └────────────────┬────────────────┘
                       ▼
      [GitLab MR Payload / Markdown Export + Immutable Audit Log]
~~~

### Key Engineering Trade-offs
- **Sequential Multi-Agent Specialization vs. Single Prompt:** Splitting drafting, technical auditing, and tone optimization isolates failure modes and enables selective stage reruns (`/api/drafts/{job_id}/refine`) without regenerating from scratch.
- **Deterministic Grounded Fallback:** If an external LLM rate-limits or runs offline, the orchestration engine degrades gracefully into deterministic fact-grounded synthesis so editorial workflows never stall.
- **Hard Governance Gate:** `/api/publish/export` enforces HTTP `403` until an authorized reviewer (`technical_reviewer`, `docs_lead`, or `publishing_approver`) signs off.

---

## 3. Product Surfaces (6 Interactive Views)
1. **Content Intake Workspace:** Structured intake form + 4 one-click demo scenarios (Release Note, API Reference, Technical Docs, Developer Blog).
2. **Context Builder (RAG Inspector):** Displays extracted facts, missing prerequisites, source confidence score, and matched GitLab knowledge chunks.
3. **Agent Workflow Console:** Stage-by-stage execution telemetry (`duration_ms`, `prompt_version`) and selective stage rerun controls.
4. **Review-Ready Draft Editor:** Side-by-side Markdown editor, inline `[SRC-XXX]` citations, technical risk flags, RBAC role selector, and approval/export gates.
5. **Style & Knowledge Library:** Searchable repository of GitLab Pajamas writing rules and reference docs.
6. **Publishing Operations Dashboard:** Real-time throughput metrics, quality scorecards, and immutable governance audit trail.

---

## 4. API Endpoints Reference

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `POST` | `/api/content-jobs` | Create a new content job with metadata and raw technical inputs |
| `POST` | `/api/context-pack` | Normalize inputs, run RAG retrieval, and detect missing gaps |
| `POST` | `/api/agent-workflow/run` | Execute the 5-agent sequential pipeline and score quality |
| `GET` | `/api/content-jobs/{job_id}` | Retrieve job state, versions, reviews, and audit logs |
| `POST` | `/api/drafts/{job_id}/review` | Record human review decisions with RBAC self-approval protection |
| `POST` | `/api/drafts/{job_id}/refine` | Selectively rerun a single agent stage with reviewer instructions |
| `POST` | `/api/publish/export` | Export approved content to Markdown or GitLab MR payload |
| `GET` | `/api/metrics` | Return operational throughput, rework rate, and quality metrics |

---

## 5. How to Run Locally

### Backend (FastAPI + Python 3.9+)
~~~bash
python3 -m venv venv
source venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env
uvicorn backend.main:app --reload --port 8000
~~~

### Frontend (Next.js 14 + Tailwind CSS)
~~~bash
cd frontend
npm install
npm run dev
~~~
Open `http://localhost:3000` in your browser.

### Run Automated Tests
~~~bash
python -m pytest -v
~~~

---

## 6. Evaluation, Reliability & Known Limitations
- **Automated Quality Scoring (`ai/evaluator.py`):** Evaluates every draft across citation completeness (`[SRC-XXX]` / `[SRC-INPUT]`), structural formatting, source confidence, and unresolved risk penalties.
- **Hallucination & Edge-Case Handling:** Unverified informal notes (e.g., Slack rumors or missing tier details) are flagged as `[NEEDS SME CONFIRMATION]` rather than published as fact.
- **Known Limitations & Future Roadmap:** Currently uses SQLite for zero-config portability; production scale at GitLab would migrate storage to PostgreSQL + `pgvector` and connect directly to GitLab Webhooks for automatic MR diff ingestion.

---

## 7. Solo Ownership & Engineering Contribution
Designed, architected, implemented, tested, and deployed **100% independently** across all system layers:
- **Product & UX Design:** Built the 6-surface Next.js workspace, side-by-side draft editor, and operational metrics dashboard.
- **AI & Prompt Engineering:** Engineered the 5-agent pipeline, versioned prompt registry (`v1.2-gitlab-gov`), RAG retrieval layer, and automated citation evaluator.
- **Backend, Security & QA:** Implemented all 8 FastAPI endpoints, SQLite persistence, RBAC approval rules, export blocking gates, and `pytest` end-to-end test suite.
