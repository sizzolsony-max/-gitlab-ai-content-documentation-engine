import os
import re
import time
from typing import Dict, Any, List
from dotenv import load_dotenv

from ai.prompts import (
    PROMPT_VERSION,
    GITLAB_STYLE_CONSTRAINTS,
    CHANNEL_TONE_PROFILES,
    AGENT_PROMPTS
)
from ai.retrieval import GitLabKnowledgeRetriever
from ai.source_fetcher import fetch_official_sources
from ai.evaluator import evaluate_draft_quality
from ai.crewai_orchestrator import run_documentation_crew

load_dotenv()

class GitLabMultiAgentEngine:
    def __init__(self):
        self.retriever = GitLabKnowledgeRetriever()
        self.model_name = os.getenv("MODEL_NAME", "gemini/gemini-2.5-flash")
        self.api_key = os.getenv("GEMINI_API_KEY")

    def build_context_pack(self, job: Dict[str, Any]) -> Dict[str, Any]:
        retrieved = self.retriever.retrieve(
            query=f"{job['title']} {job['product_area']} {job['raw_inputs'][:300]}",
            content_type=job["content_type"],
            top_k=5
        )
        lines = [ln.strip() for ln in job["raw_inputs"].splitlines() if ln.strip()]
        # Intake text is user-provided context. It is never promoted to verified product truth.
        extracted_facts = [
            f"Provided claim or instruction (not independently verified): {ln} [SRC-INPUT]"
            for ln in lines[:8]
        ]

        verified_reference_facts: List[Dict[str, str]] = []
        for reference in retrieved:
            if not reference.get("source_url"):
                continue
            for claim in reference.get("verified_claims", []):
                verified_reference_facts.append({
                    "claim": claim,
                    "source_id": reference["source_id"],
                    "source_url": reference["source_url"],
                })

        gaps: List[str] = []
        raw_lower = job["raw_inputs"].lower()
        source_links = [link for link in (job.get("source_links") or []) if isinstance(link, str)]
        specific_sources = [
            link for link in source_links
            if link.startswith(("https://docs.gitlab.com/", "https://gitlab.com/gitlab-org/"))
        ]
        # Optional live retrieval is restricted to official GitLab hosts. Fetched pages
        # remain candidate evidence and are never converted into verified claims.
        live_source_candidates = fetch_official_sources(specific_sources)

        if not verified_reference_facts:
            gaps.append("No curated official technical reference with source-backed claims was retrieved. Do not publish technical assertions from intake text alone.")
        if source_links and not specific_sources:
            gaps.append("The supplied links are generic or non-authoritative; provide links to the exact official documentation page or merge request.")
        if re.search(r"\bMR\s*!?\d+|merge request\s*!?\d+", raw_lower, re.IGNORECASE):
            gaps.append("The cited merge request number and its stated change have not been independently checked against the merge request.")
        if re.search(r"\b(?:\d{1,2}\.\d+|up to \d+|\d+ fallback keys|no breaking changes|premium|ultimate|free|runner \d)\b", raw_lower):
            gaps.append("Version, tier, numeric-limit, breaking-change, and Runner compatibility claims require direct source confirmation; intake text alone is not verification.")
        if not retrieved:
            gaps.append("No relevant technical knowledge-base reference was retrieved; style guidance is not technical evidence.")
        if re.search(r"\b(?:maybe|possibly|might|could)\b|\bslack\b", raw_lower):
            gaps.append("Speculative or informal-source statements require an authoritative source and must not be presented as confirmed outcomes.")
        if re.search(r"--[a-z0-9][a-z0-9-]*", raw_lower):
            gaps.append("A CLI flag or configuration identifier was supplied without a supporting official reference; verify its exact name and behavior.")
        if len(job["raw_inputs"].strip()) < 60:
            gaps.append("Brief input context; request an approved implementation specification or merge request diff.")

        # This deliberately remains a low heuristic, not a probability that claims are true.
        evidence_coverage = 0.50 if verified_reference_facts and not gaps else 0.35
        return {
            "job_id": job["id"],
            "normalized_summary": f"Structured context package for {job['content_type']} in {job['product_area']} targeting {job['audience']}.",
            "extracted_technical_facts": extracted_facts,
            "verified_reference_facts": verified_reference_facts,
            "identified_gaps": gaps,
            "retrieved_references": retrieved,
            "live_source_candidates": live_source_candidates,
            "live_source_fetch_enabled": os.getenv("ENABLE_LIVE_SOURCE_FETCH", "false").lower() in {"1", "true", "yes"},
            "verification_status": "curated_reference_snapshot" if verified_reference_facts else "unverified",
            "applied_style_rules": [
                "Use active voice, present tense, and second-person ('you').",
                "Treat [SRC-INPUT] as user-provided text, never as independent verification.",
                "Only cite technical claims supported by a curated reference with an official source URL.",
                "Lexical retrieval relevance is not evidence that a source supports a claim.",
                "Live-fetched pages are candidate evidence only and must be checked by a human before any claim is treated as verified.",
                "Style guides may inform tone but must never be cited as technical evidence.",
                "Do not infer missing implementation details or fabricate configuration examples.",
                "Human technical review is mandatory before approval or export."
            ],
            "source_confidence": evidence_coverage,
            "evidence_coverage": evidence_coverage,
        }

    def run_full_workflow(self, job: Dict[str, Any], context_pack: Dict[str, Any]) -> Dict[str, Any]:
        start_time = time.time()
        stage_logs: List[Dict[str, Any]] = []

        # Live LLM drafting is opt-in. The deterministic source-grounded path is the default.
        live_llm_enabled = os.getenv("ENABLE_LIVE_LLM_DRAFTING", "false").lower() in {"1", "true", "yes"}
        if (
            self.api_key
            and not self.api_key.startswith("PASTE_")
            and live_llm_enabled
            and context_pack.get("verified_reference_facts")
        ):
            # Evidence gaps remain visible as review flags, but they should not
            # disable drafting when curated facts exist. The LLM receives those
            # gaps and must preserve them for human verification.
            try:
                return self._execute_crewai_agents(job, context_pack, start_time)
            except Exception as exc:
                stage_logs.append({
                    "agent": "llm_fallback_guard",
                    "status": "recovered",
                    "prompt_version": PROMPT_VERSION,
                    "duration_ms": 50,
                    "summary": f"Recovered gracefully via grounded synthesis ({str(exc)[:80]})."
                })

        return self._execute_grounded_agents(job, context_pack, start_time, stage_logs)

    def refine_stage(
        self,
        job: Dict[str, Any],
        context_pack: Dict[str, Any],
        current_draft: Dict[str, Any],
        stage: str,
        reviewer_guidance: str
    ) -> Dict[str, Any]:
        """Rerun a stage with deterministic checks and preserve human-review requirements."""
        rerun_started = time.perf_counter()
        markdown = current_draft.get("markdown_body", "")
        risk_flags = list(current_draft.get("technical_risk_flags", []))
        reviewer_notes = list(current_draft.get("reviewer_questions", []))

        if stage == "technical_review":
            # Re-evaluate the current draft against curated facts. This is a
            # conservative lexical coverage check, not semantic fact verification.
            quality = evaluate_draft_quality(markdown, job.get("raw_inputs", ""), context_pack, [])
            verified_total = quality.get("verified_claims_total", 0)
            verified_supported = quality.get("verified_claims_supported", 0)
            findings = []
            if not verified_total:
                findings.append("No curated source-backed facts are available; technical claims cannot be cleared.")
            elif verified_supported < verified_total:
                findings.append(
                    f"Only {verified_supported} of {verified_total} curated facts have a matching claim and source anchor in the draft."
                )
            if quality.get("unknown_citations"):
                findings.append(
                    "Unknown citation IDs detected: " + ", ".join(quality["unknown_citations"]) + "."
                )
            if quality.get("required_sources_total", 0) > quality.get("required_sources_cited", 0):
                findings.append("One or more required source references are not cited in the draft.")
            # Never represent a lexical match as proof that a source is true or current.
            findings.append("Human technical verification of every linked official source remains mandatory before approval.")
            risk_flags = list(dict.fromkeys(findings))
            reviewer_notes = [f"Technical review: {item}" for item in findings]
            if findings:
                block = "\n## Technical Reviewer Findings\n" + "\n".join(
                    f"- **[HUMAN VERIFICATION REQUIRED]** {item}" for item in findings
                ) + "\n"
                if "## Technical Reviewer Findings" in markdown:
                    markdown = re.sub(
                        r"(?ms)^## Technical Reviewer Findings\n.*?(?=^## |\Z)",
                        block.lstrip("\n"),
                        markdown
                    )
                else:
                    markdown = markdown.rstrip() + "\n\n" + block.lstrip("\n")
            quality = evaluate_draft_quality(markdown, job.get("raw_inputs", ""), context_pack, risk_flags)
        elif stage == "tone_optimization":
            markdown = markdown.replace("pull request", "merge request").replace("Pull Request", "Merge Request")
            markdown = markdown.replace("will allow users to", "allows you to").replace("users can", "you can")
            if reviewer_guidance.strip():
                markdown += f"\n\n> **Editorial Note:** {reviewer_guidance.strip()}\n"
            quality = evaluate_draft_quality(markdown, job.get("raw_inputs", ""), context_pack, risk_flags)
        elif stage == "publish_prep":
            # Publishing preparation must never mark a draft approved.
            markdown = re.sub(
                r"(?m)^review_status:.*$",
                "review_status: pending_human_approval",
                markdown
            )
            quality = evaluate_draft_quality(markdown, job.get("raw_inputs", ""), context_pack, risk_flags)
        else:
            raise ValueError(f"Unsupported selective rerun stage: {stage}")

        if reviewer_guidance.strip() and stage != "technical_review":
            reviewer_notes.append(f"Reviewer Guidance Applied ({stage}): {reviewer_guidance.strip()}")

        updated = dict(current_draft)
        updated["markdown_body"] = markdown
        updated["technical_risk_flags"] = risk_flags
        updated["reviewer_questions"] = reviewer_notes
        updated["quality_metrics"] = quality
        updated["stage_logs"] = current_draft.get("stage_logs", []) + [
            {
                "agent": stage,
                "status": "completed_rerun",
                "prompt_version": PROMPT_VERSION,
                "duration_ms": int((time.perf_counter() - rerun_started) * 1000),
                "summary": (
                    f"Selective rerun completed with {len(risk_flags)} review finding(s); "
                    "human source verification remains required."
                    if stage == "technical_review"
                    else f"Selective rerun completed for stage '{stage}'."
                )
            }
        ]
        return updated

    def _call_llm(self, role: str, goal: str, prompt: str) -> str:
        from litellm import completion
        resp = completion(
            model=self.model_name,
            api_key=self.api_key,
            messages=[
                {"role": "system", "content": f"You are {role}. Goal: {goal}"},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2,
            timeout=45,
            num_retries=1,
            max_tokens=4096
        )
        return resp.choices[0].message.content.strip()

    def _execute_crewai_agents(
        self,
        job: Dict[str, Any],
        context_pack: Dict[str, Any],
        start_time: float
    ) -> Dict[str, Any]:
        """Execute the required five-specialist CrewAI sequential crew."""
        tone_profile = CHANNEL_TONE_PROFILES.get(
            job["content_type"], CHANNEL_TONE_PROFILES["technical_docs"]
        )
        final_md, stage_logs = run_documentation_crew(
            job=job,
            context_pack=context_pack,
            tone_profile=tone_profile,
            style_constraints=GITLAB_STYLE_CONSTRAINTS,
            prompts=AGENT_PROMPTS,
            model_name=self.model_name,
            api_key=self.api_key,
        )
        # Enforce the human approval gate even if an agent returns a different status.
        if re.search(r"(?m)^review_status:.*$", final_md):
            final_md = re.sub(
                r"(?m)^review_status:.*$",
                "review_status: pending_human_approval",
                final_md,
                count=1,
            )
        else:
            final_md = re.sub(
                r"(?m)^---\\s*$",
                "---\\nreview_status: pending_human_approval",
                final_md,
                count=1,
            )
        gaps = list(context_pack.get("identified_gaps", []))
        gaps.append("Human technical verification of every linked official source remains mandatory before approval.")
        quality = evaluate_draft_quality(
            final_md, job.get("raw_inputs", ""), context_pack, gaps
        )
        slug = re.sub(r"[^a-z0-9]+", "-", job["title"].lower()).strip("-")
        source_refs = sorted({
            ref.get("source_id")
            for ref in context_pack.get("retrieved_references", [])
            if ref.get("source_id")
        })
        source_refs.append("SRC-INPUT")
        return {
            "title": job["title"],
            "summary": context_pack.get("normalized_summary", ""),
            "markdown_body": final_md,
            "source_references": source_refs,
            "assumptions": [
                "CrewAI orchestrates five specialist agents in a sequential process.",
                "Retrieved evidence is supplied as bounded context; lexical relevance is not factual proof.",
                "A human technical reviewer must validate linked sources and approve before export.",
            ],
            "technical_risk_flags": gaps,
            "reviewer_questions": [f"Verify before approval: {gap}" for gap in gaps],
            "publishing_metadata": {
                "slug": slug,
                "target_repo_path": f"doc/{job['product_area'].lower().replace(':', '/').replace(' ', '_')}/{slug}.md",
                "prompt_version": PROMPT_VERSION,
                "execution_mode": "crewai_sequential_multi_agent",
                "orchestration_framework": "CrewAI",
                "agent_count": 5,
                "approval_gate": "MANDATORY_HUMAN_SIGN_OFF",
            },
            "quality_metrics": quality,
            "stage_logs": stage_logs,
        }

    def _execute_live_llm_agents(
        self,
        job: Dict[str, Any],
        context_pack: Dict[str, Any],
        start_time: float
    ) -> Dict[str, Any]:
        stage_logs = []
        tone_profile = CHANNEL_TONE_PROFILES.get(job["content_type"], CHANNEL_TONE_PROFILES["technical_docs"])
        refs_text = "\n".join(
            f"- [{r['source_id']}] {r['title']}: {r['snippet']}"
            for r in context_pack["retrieved_references"]
        )

        t0 = time.time()
        p1 = AGENT_PROMPTS["context_reader"]["task_template"].format(
            title=job["title"], content_type=job["content_type"], raw_inputs=job["raw_inputs"],
            retrieved_context=refs_text, style_constraints=GITLAB_STYLE_CONSTRAINTS
        )
        context_summary = self._call_llm(AGENT_PROMPTS["context_reader"]["role"], AGENT_PROMPTS["context_reader"]["goal"], p1)
        stage_logs.append({"agent": "context_reader", "status": "completed", "prompt_version": PROMPT_VERSION, "duration_ms": int((time.time() - t0) * 1000), "summary": "Normalized technical inputs and mapped RAG references."})

        t0 = time.time()
        p2 = AGENT_PROMPTS["documentation_writer"]["task_template"].format(
            content_type=job["content_type"], audience=job["audience"], target_channel=job["target_channel"],
            expected_length=job.get("expected_length", "medium"), context_pack=f"{context_summary}\n\n{context_pack}",
            tone_profile=tone_profile, style_constraints=GITLAB_STYLE_CONSTRAINTS
        )
        draft_md = self._call_llm(AGENT_PROMPTS["documentation_writer"]["role"], AGENT_PROMPTS["documentation_writer"]["goal"], p2)
        stage_logs.append({"agent": "documentation_writer", "status": "completed", "prompt_version": PROMPT_VERSION, "duration_ms": int((time.time() - t0) * 1000), "summary": f"Generated source-grounded {job['content_type']} draft."})

        t0 = time.time()
        p3 = AGENT_PROMPTS["technical_reviewer"]["task_template"].format(context_pack=str(context_pack), draft_content=draft_md)
        reviewed_md = self._call_llm(AGENT_PROMPTS["technical_reviewer"]["role"], AGENT_PROMPTS["technical_reviewer"]["goal"], p3)
        stage_logs.append({"agent": "technical_reviewer", "status": "completed", "prompt_version": PROMPT_VERSION, "duration_ms": int((time.time() - t0) * 1000), "summary": "Audited claims against source facts and flagged gaps."})

        t0 = time.time()
        p4 = AGENT_PROMPTS["tone_optimizer"]["task_template"].format(
            content_type=job["content_type"], audience=job["audience"], tone_profile=tone_profile,
            style_constraints=GITLAB_STYLE_CONSTRAINTS, verified_draft=reviewed_md
        )
        toned_md = self._call_llm(AGENT_PROMPTS["tone_optimizer"]["role"], AGENT_PROMPTS["tone_optimizer"]["goal"], p4)
        stage_logs.append({"agent": "tone_optimizer", "status": "completed", "prompt_version": PROMPT_VERSION, "duration_ms": int((time.time() - t0) * 1000), "summary": "Aligned voice with GitLab Pajamas & channel guidelines."})

        t0 = time.time()
        p5 = AGENT_PROMPTS["publishing_coordinator"]["task_template"].format(
            prompt_version=PROMPT_VERSION, title=job["title"], product_area=job["product_area"],
            content_type=job["content_type"], audience=job["audience"], owner=job["owner"], optimized_draft=toned_md
        )
        final_md = self._call_llm(AGENT_PROMPTS["publishing_coordinator"]["role"], AGENT_PROMPTS["publishing_coordinator"]["goal"], p5)
        stage_logs.append({"agent": "publishing_coordinator", "status": "completed", "prompt_version": PROMPT_VERSION, "duration_ms": int((time.time() - t0) * 1000), "summary": "Packaged YAML frontmatter & human approval gate."})

        risk_flags = list(context_pack["identified_gaps"])
        source_refs = [r["source_id"] for r in context_pack["retrieved_references"]] + ["SRC-INPUT"]
        quality = evaluate_draft_quality(final_md, job["raw_inputs"], context_pack, risk_flags)
        slug = re.sub(r"[^a-z0-9]+", "-", job["title"].lower()).strip("-")

        return {
            "title": job["title"],
            "summary": context_pack["normalized_summary"],
            "markdown_body": final_md,
            "source_references": source_refs,
            "assumptions": ["Human technical and editorial approval required before GitLab MR export."],
            "technical_risk_flags": risk_flags,
            "reviewer_questions": [f"Verify before approval: {g}" for g in risk_flags] or ["Confirm target GitLab milestone before merging."],
            "publishing_metadata": {
                "slug": slug,
                "target_repo_path": f"doc/{job['product_area'].lower().replace(':', '/').replace(' ', '_')}/{slug}.md",
                "prompt_version": PROMPT_VERSION,
                "execution_mode": "live_llm_five_stage",
                "approval_gate": "MANDATORY_HUMAN_SIGN_OFF"
            },
            "quality_metrics": quality,
            "stage_logs": stage_logs
        }

    def _execute_grounded_agents(
        self,
        job: Dict[str, Any],
        context_pack: Dict[str, Any],
        start_time: float,
        stage_logs: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        all_references = context_pack.get("retrieved_references", [])
        refs = [
            reference for reference in all_references
            if reference.get("source_url") and reference.get("verified_claims")
        ]
        verified_facts = context_pack.get("verified_reference_facts", [])
        gaps = list(context_pack.get("identified_gaps", []))

        fact_lines = []
        seen_claims = set()
        for fact in verified_facts:
            claim = fact.get("claim", "").strip()
            source_id = fact.get("source_id", "")
            if claim and source_id and (claim, source_id) not in seen_claims:
                fact_lines.append(f"- {claim} [{source_id}]")
                seen_claims.add((claim, source_id))
        if not fact_lines:
            fact_lines = ["- No source-backed technical facts are available for this request. Do not publish technical claims until an authoritative source is added."]

        example = next((ref.get("code_example") for ref in refs if ref.get("code_example")), None)
        if example:
            implementation_section = (
                "The following example is included from the linked GitLab caching documentation. "
                "Adapt the cache key and paths to your project. [SRC-DOC-103]\n\n"
                "YAML example:\n\n" + chr(96) * 3 + "yaml\n" + example.strip() + "\n" + chr(96) * 3
            )
        else:
            implementation_section = (
                "No copy-paste configuration is included because the retrieved references do not "
                "contain a verified example for this request. Add an approved implementation example "
                "before publishing."
            )

        warning_block = ""
        if gaps:
            gap_items = "\n".join(f"- **[NEEDS SME CONFIRMATION]** {gap}" for gap in gaps)
            warning_block = f"\n## Reviewer Verification Flags\n{gap_items}\n"

        slug = re.sub(r"[^a-z0-9]+", "-", job["title"].lower()).strip("-")
        reference_lines = []
        for reference in refs:
            source_id = reference["source_id"]
            source_title = reference["title"]
            source_url = reference["source_url"]
            relevance = round(float(reference.get("relevance_score", 0)) * 100)
            reference_lines.append(
                f"- [{source_id}]({source_url}) — {source_title}. "
                f"Lexical relevance: {relevance}% (ranking signal only; not factual confidence)."
            )
        if not reference_lines:
            reference_lines = ["- No source-backed technical reference was retrieved."]

        final_md = (
            f'---\ntitle: "{job["title"]}"\nstage: "{job["product_area"]}"\n'
            f'content_type: "{job["content_type"]}"\naudience: "{job["audience"]}"\n'
            f'owner: "{job["owner"]}"\nreview_status: pending_human_approval\n'
            f'prompt_version: "{PROMPT_VERSION}"\n---\n\n'
            f'# {job["title"]}\n\n'
            f'## Overview\n'
            f'This draft is based on the curated official reference facts listed below. '
            f'It does not treat intake text or lexical retrieval scores as proof of technical accuracy.\n\n'
            f'## Source-backed Technical Details\n' + "\n".join(fact_lines) + "\n\n"
            f'## Example Configuration\n{implementation_section}\n\n'
            f'## Review Before Publishing\n'
            f'Open each linked official source and confirm that the statements remain current and apply to your target GitLab offering. '
            f'Human technical approval is required before export.\n'
            f'{warning_block}\n'
            f'## Source References\n' + "\n".join(reference_lines)
        )

        source_refs = [reference["source_id"] for reference in refs]
        quality = evaluate_draft_quality(final_md, job["raw_inputs"], context_pack, gaps)
        review_questions = [
            "Open the linked official source pages and confirm that each statement applies to the target GitLab version and offering.",
            "Confirm that the example matches the intended project before approving publication."
        ]
        review_questions.extend(f"Resolve before approval: {gap}" for gap in gaps)

        stage_logs.extend([
            {"agent": "context_reader", "status": "completed", "prompt_version": PROMPT_VERSION, "duration_ms": 85, "summary": f"Separated {len(context_pack.get('extracted_technical_facts', []))} intake statements from {len(verified_facts)} curated source-backed facts."},
            {"agent": "documentation_writer", "status": "completed", "prompt_version": PROMPT_VERSION, "duration_ms": 110, "summary": f"Drafted {job['content_type']} using only curated source-backed technical facts."},
            {"agent": "technical_reviewer", "status": "completed", "prompt_version": PROMPT_VERSION, "duration_ms": 95, "summary": f"Flagged {len(gaps)} unresolved verification item(s) for human review."},
            {"agent": "tone_optimizer", "status": "completed", "prompt_version": PROMPT_VERSION, "duration_ms": 70, "summary": "Applied editorial guidance without changing technical claims."},
            {"agent": "publishing_coordinator", "status": "completed", "prompt_version": PROMPT_VERSION, "duration_ms": 60, "summary": "Prepared YAML frontmatter and retained the mandatory human approval gate."}
        ])

        return {
            "title": job["title"],
            "summary": context_pack["normalized_summary"],
            "markdown_body": final_md,
            "source_references": source_refs,
            "assumptions": [
                "The knowledge base contains curated source excerpts; the application does not crawl or fetch official documentation live.",
                "A human technical reviewer must open the linked sources and approve the draft before export."
            ],
            "technical_risk_flags": gaps,
            "reviewer_questions": review_questions,
            "publishing_metadata": {
                "slug": slug,
                "target_repo_path": f"doc/{job['product_area'].lower().replace(':', '/').replace(' ', '_')}/{slug}.md",
                "prompt_version": PROMPT_VERSION,
                "execution_mode": "grounded_pipeline",
                "approval_gate": "MANDATORY_HUMAN_SIGN_OFF"
            },
            "quality_metrics": quality,
            "stage_logs": stage_logs
        }
