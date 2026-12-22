# Submission Demo Script — GitLab AI Content & Documentation Engine

**Target duration:** 5–7 minutes  
**Environment:** Open the deployed preview in a clean browser session. Use the seeded “Per-cache fallback keys in GitLab CI/CD 16.0” example. Do not show API keys, account settings, or private data.

## 0:00–0:40 — Problem and outcome
“Engineering teams need release notes and technical documentation that are accurate, consistent, and reviewed. This prototype turns an engineering brief into a source-referenced draft, shows its evidence and risk flags, and keeps a human approval gate before export.”

State the intended users: technical writers, product/documentation owners, and engineering reviewers. State the success criteria: relevant evidence, traceable citations, visible uncertainty, structured output, and no export before approval.

## 0:40–1:30 — Intake
1. Open **Content Intake**.
2. Load the sample per-cache fallback-key scenario.
3. Point out the content type, audience, product area, official source links, and raw brief.
4. Explain that user-provided text is treated as unverified input, not automatically as product truth.
5. Run the end-to-end job and show the generated job ID.

## 1:30–2:20 — Context and retrieval
1. Open **Context Builder** for the new job.
2. Show the retrieved GitLab references and their source IDs/URLs.
3. Distinguish curated source-backed claims from user intake and candidate-fetched material.
4. Explain that retrieval relevance ranks documents; it does not prove a claim.
5. Point out any evidence gaps and explain why they remain visible.

## 2:20–3:20 — Five-stage workflow
1. Open **Workflow Console**.
2. Walk through Context Reader, Documentation Writer, Technical Reviewer, Tone Optimizer, and Publishing Coordinator.
3. Show the five specialist agents and explain that the live path uses CrewAI `Agent`, `Task`, and a sequential `Crew`. Confirm the execution mode in the stage trace; if the provider is unavailable, state that the deterministic fallback is running rather than claiming a live CrewAI run.
4. Point out whether the execution mode is `crewai_sequential_multi_agent` or the deterministic fallback. Do not claim CrewAI executed unless the run metadata confirms it.
5. Mention that a provider failure falls back to grounded synthesis rather than failing the job.

## 3:20–4:30 — Draft quality and safety
1. Open **Draft Editor**.
2. Show the Markdown draft, source references, citation coverage, structure, and source-grounding metrics.
3. Explain that the readiness score is a heuristic, not a factuality probability.
4. Show unknown citation count and hallucination guard state.
5. Explain that unresolved evidence flags require a human reviewer even when a draft is readable.

## 4:30–5:30 — Human review and export gate
1. Attempt export before approval and show that the API blocks it.
2. Record a reviewer decision with a short review note.
3. Show the status change and audit entry.
4. Prepare the approved Markdown export.
5. Explain that Markdown export prepares a file. If GitLab credentials are configured, use the GitLab MR action to create a branch, commit, and merge request; the application never merges it automatically. If credentials are not configured, show the explicit configuration-required response and use Markdown export.

## 5:30–6:30 — Edge case and close
1. If time permits, create a second brief containing an unsupported version/tier/numeric claim or a fake citation ID.
2. Show that the evidence gap or unknown citation is surfaced and the guard requires human verification.
3. Close with the limitations: no server-side authenticated RBAC, GitLab publishing requires a backend project token and project ID, a small curated knowledge corpus, and heuristic rather than semantic factuality evaluation.

## Final narration
“The prototype demonstrates a complete documentation preparation and review flow with traceable sources, explicit uncertainty, regression tests, and a human approval gate. It is designed to accelerate review preparation, not replace engineering verification or final approval.”
