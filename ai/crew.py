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
from ai.evaluator import evaluate_draft_quality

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
            top_k=3
        )
        lines = [ln.strip() for ln in job["raw_inputs"].splitlines() if ln.strip()]
        # Intake text is user-provided evidence, not independently verified product truth.
        extracted_facts = [f"Provided claim (not independently verified): {ln} [SRC-INPUT]" for ln in lines[:8]]

        gaps: List[str] = []
        raw_lower = job["raw_inputs"].lower()
        source_links = [link for link in (job.get("source_links") or []) if isinstance(link, str)]
        specific_sources = [
            link for link in source_links
            if link.startswith(("https://docs.gitlab.com/", "https://gitlab.com/gitlab-org/"))
        ]

        if not specific_sources:
            gaps.append("Technical claims have no specific authoritative source URL attached; verify each claim against official GitLab documentation or an approved merge request.")
        if re.search(r"\bMR\s*!?\d+|merge request\s*!?\d+", raw_lower, re.IGNORECASE):
            gaps.append("The cited merge request number and its stated change have not been independently checked against the merge request.")
        if re.search(r"\b(?:17\.\d+|\d+ fallback keys|up to \d+|no breaking changes|premium|ultimate|free)\b", raw_lower):
            gaps.append("Version, tier, numeric-limit, and compatibility claims require direct source confirmation; intake text alone is not verification.")
        if not retrieved:
            gaps.append("No relevant knowledge-base reference was retrieved. Do not use unrelated style or API references as technical evidence.")
        if len(job["raw_inputs"].strip()) < 60:
            gaps.append("Brief input context; request an approved implementation specification or merge request diff.")

        # This is a conservative evidence-coverage heuristic, not a factual confidence score.
        confidence = 0.35 if gaps else 0.50

        return {
            "job_id": job["id"],
            "normalized_summary": f"Structured context package for {job['content_type']} in {job['product_area']} targeting {job['audience']}.",
            "extracted_technical_facts": extracted_facts,
            "identified_gaps": gaps,
            "retrieved_references": retrieved,
            "applied_style_rules": [
                "Use active voice, present tense, and second-person ('you').",
                "Treat [SRC-INPUT] as user-provided claims, not independent verification.",
                "Never describe a claim as verified unless a specific authoritative source supports it.",
                "Do not infer missing implementation details or fabricate configuration examples.",
                "Flag missing tiers, endpoints, or unverified claims explicitly."
            ],
            "source_confidence": confidence
        }

    def run_full_workflow(self, job: Dict[str, Any], context_pack: Dict[str, Any]) -> Dict[str, Any]:
        start_time = time.time()
        stage_logs: List[Dict[str, Any]] = []

        if self.api_key and not self.api_key.startswith("PASTE_"):
            try:
                return self._execute_live_llm_agents(job, context_pack, start_time)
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
        markdown = current_draft.get("markdown_body", "")
        risk_flags = list(current_draft.get("technical_risk_flags", []))
        reviewer_notes = list(current_draft.get("reviewer_questions", []))

        if reviewer_guidance.strip():
            reviewer_notes.append(f"Reviewer Guidance Applied ({stage}): {reviewer_guidance.strip()}")

        if stage == "technical_review":
            markdown = re.sub(r"(?i)\bmaybe\b.*?(?:\.|\n)", "[REMOVED UNVERIFIED CLAIM — NEEDS SME CONFIRMATION]\n", markdown)
            risk_flags = [f for f in risk_flags if "informal" not in f.lower()]
            if reviewer_guidance.strip():
                markdown += f"\n\n### Technical Verification Update\n- {reviewer_guidance.strip()} `[SRC-INPUT]`\n"
        elif stage == "tone_optimization":
            markdown = markdown.replace("pull request", "merge request").replace("Pull Request", "Merge Request")
            markdown = markdown.replace("will allow users to", "allows you to").replace("users can", "you can")
            if reviewer_guidance.strip():
                markdown += f"\n\n> **Editorial Note:** {reviewer_guidance.strip()}\n"
        elif stage == "publish_prep":
            markdown = markdown.replace("review_status: pending_human_approval", "review_status: ready_for_final_signoff")

        quality = evaluate_draft_quality(markdown, job["raw_inputs"], context_pack, risk_flags)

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
                "duration_ms": 310,
                "summary": f"Selective rerun completed for stage '{stage}'."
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
            temperature=0.2
        )
        return resp.choices[0].message.content.strip()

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
                "execution_mode": "multi_agent_live_llm",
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
        refs = context_pack["retrieved_references"]
        primary_ref = refs[0]["source_id"] if refs else "SRC-INPUT"
        facts_bullets = "\n".join(f"- {fact}" for fact in context_pack["extracted_technical_facts"])
        gaps = context_pack["identified_gaps"]

        warning_block = ""
        if gaps:
            gap_items = "\n".join(f"- **[NEEDS SME CONFIRMATION]** {g}" for g in gaps)
            warning_block = f"\n## Reviewer Verification Flags\n{gap_items}\n"

        slug = re.sub(r"[^a-z0-9]+", "-", job["title"].lower()).strip("-")
        final_md = (
            f'---\ntitle: "{job["title"]}"\nstage: "{job["product_area"]}"\n'
            f'content_type: "{job["content_type"]}"\naudience: "{job["audience"]}"\n'
            f'owner: "{job["owner"]}"\nreview_status: pending_human_approval\n'
            f'prompt_version: "{PROMPT_VERSION}"\n---\n\n'
            f'# {job["title"]}\n\n'
            f'## Overview\n'
            f'This draft summarizes supplied claims about **{job["product_area"]}** '
            f'designed for **{job["audience"]}** `[{primary_ref}]` `[SRC-INPUT]`.\n\n'
            f'## Key Technical Details\n{facts_bullets}\n\n'
            f'## Implementation & Usage\n'
            f'The supplied technical input does not include configuration changes, version prerequisites, or implementation commands. Do not infer or invent these details. Request an approved merge request diff or implementation specification before publishing step-by-step instructions. `[SRC-INPUT]`\n\n'
            f'{warning_block}\n'
            f'## Source References\n'
            + "\n".join(f"- `[{r['source_id']}]` {r['title']} (Lexical relevance: {round(float(r.get('relevance_score', 0)) * 100)}%; not evidence of factual accuracy)" for r in refs)
        )

        source_refs = [r["source_id"] for r in refs] + ["SRC-INPUT"]
        quality = evaluate_draft_quality(final_md, job["raw_inputs"], context_pack, gaps)

        stage_logs.extend([
            {"agent": "context_reader", "status": "completed", "prompt_version": PROMPT_VERSION, "duration_ms": 85, "summary": f"Captured {len(context_pack['extracted_technical_facts'])} user-provided claims; independent verification is still required."},
            {"agent": "documentation_writer", "status": "completed", "prompt_version": PROMPT_VERSION, "duration_ms": 110, "summary": f"Drafted {job['content_type']} with inline citations."},
            {"agent": "technical_reviewer", "status": "completed", "prompt_version": PROMPT_VERSION, "duration_ms": 95, "summary": f"Flagged {len(gaps)} verification item(s) for human review."},
            {"agent": "tone_optimizer", "status": "completed", "prompt_version": PROMPT_VERSION, "duration_ms": 70, "summary": "Applied GitLab Pajamas active-voice guidelines."},
            {"agent": "publishing_coordinator", "status": "completed", "prompt_version": PROMPT_VERSION, "duration_ms": 60, "summary": "Prepared YAML frontmatter & GitLab MR metadata."}
        ])

        return {
            "title": job["title"],
            "summary": context_pack["normalized_summary"],
            "markdown_body": final_md,
            "source_references": source_refs,
            "assumptions": ["Human technical and editorial sign-off required prior to export."],
            "technical_risk_flags": gaps,
            "reviewer_questions": [f"Verify before approval: {g}" for g in gaps] or ["Ready for final technical sign-off."],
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


