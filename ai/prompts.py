PROMPT_VERSION = "v1.2-gitlab-gov"

GITLAB_STYLE_CONSTRAINTS = """
GITLAB EDITORIAL & TECHNICAL WRITING RULES (MANDATORY):
1. Use active voice, second person ("you"), and present tense.
2. Never invent API endpoints, CLI flags, configuration keys, or version numbers not present in the Context Pack.
3. Every technical claim must reference a [SRC-XXX] or [SRC-INPUT] identifier.
4. If information is missing or ambiguous, explicitly mark it as `[NEEDS SME CONFIRMATION: <reason>]` rather than guessing.
5. Follow GitLab Pajamas terminology: use "merge request" (not pull request), "project" (not repository), and "CI/CD pipeline".
"""

CHANNEL_TONE_PROFILES = {
    "release_notes": "Concise, impact-first, scannable. Lead with user value, followed by configuration steps and tier availability.",
    "technical_docs": "Instructional, task-oriented, objective, and exact. Use numbered steps, prerequisites, and copy-pasteable code blocks.",
    "developer_blog": "Engaging, practitioner-to-practitioner engineering narrative. Explain the architectural 'why' before the 'how', avoiding hype.",
    "api_reference": "Strictly specification-driven. Document HTTP method, path, authentication scope, request parameters, response schema, and error codes.",
    "onboarding_guide": "Welcoming, progressive, milestone-driven. Break complex setup into clear checkpoints with verification steps."
}

AGENT_PROMPTS = {
    "context_reader": {
        "version": PROMPT_VERSION,
        "role": "Senior Technical Context Analyst",
        "goal": "Normalize raw engineering inputs, extract verifiable technical facts, detect missing details, and map retrieved GitLab knowledge.",
        "task_template": """
Analyze the raw technical inputs and retrieved GitLab knowledge for job "{title}" ({content_type}).

RAW INPUTS:
{raw_inputs}

RETRIEVED KNOWLEDGE & STYLE RULES:
{retrieved_context}

{style_constraints}

Extract verified technical facts, identify missing gaps or unverified claims, and summarize cleanly.
"""
    },
    "documentation_writer": {
        "version": PROMPT_VERSION,
        "role": "Staff Technical Writer",
        "goal": "Generate a well-structured, source-grounded first draft tailored to the requested content type and audience.",
        "task_template": """
Draft a {content_type} for audience "{audience}" on channel "{target_channel}" (target length: {expected_length}).

APPROVED CONTEXT PACK:
{context_pack}

CHANNEL TONE PROFILE:
{tone_profile}

{style_constraints}

Output structured Markdown with clear headings, inline [SRC-XXX] / [SRC-INPUT] citations, and code examples where relevant.
"""
    },
    "technical_reviewer": {
        "version": PROMPT_VERSION,
        "role": "Principal Engineering & Accuracy Reviewer",
        "goal": "Audit every technical claim, CLI command, and API detail against the Context Pack and flag unsupported statements.",
        "task_template": """
Audit the draft below strictly against the Approved Context Pack. Remove or flag any unsupported claim, verify security/token guidance, and return the corrected Markdown.

APPROVED CONTEXT PACK:
{context_pack}

DRAFT TO AUDIT:
{draft_content}
"""
    },
    "tone_optimizer": {
        "version": PROMPT_VERSION,
        "role": "GitLab Editorial & Developer Voice Lead",
        "goal": "Align clarity, structure, readability, and channel-specific voice with GitLab guidelines without altering technical facts.",
        "task_template": """
Optimize the technically verified draft for "{content_type}" aimed at "{audience}".

CHANNEL TONE PROFILE:
{tone_profile}

{style_constraints}

VERIFIED DRAFT:
{verified_draft}

Return only the polished Markdown draft with all [SRC-XXX] citations preserved.
"""
    },
    "publishing_coordinator": {
        "version": PROMPT_VERSION,
        "role": "Documentation Operations & GitLab MR Coordinator",
        "goal": "Package the refined content with YAML frontmatter and governance metadata.",
        "task_template": """
Prefix the optimized Markdown draft below with valid GitLab YAML frontmatter (title, stage, content_type, audience, owner, review_status: pending_human_approval, prompt_version: {prompt_version}).

TITLE: {title} | STAGE: {product_area} | TYPE: {content_type} | AUDIENCE: {audience} | OWNER: {owner}

OPTIMIZED DRAFT:
{optimized_draft}

Return the complete Markdown document starting with --- frontmatter ---.
"""
    }
}
