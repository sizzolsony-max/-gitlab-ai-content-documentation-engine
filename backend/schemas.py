from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class ContentType(str, Enum):
    RELEASE_NOTES = "release_notes"
    TECHNICAL_DOCS = "technical_docs"
    DEVELOPER_BLOG = "developer_blog"
    API_REFERENCE = "api_reference"
    ONBOARDING_GUIDE = "onboarding_guide"

class JobStatus(str, Enum):
    INTAKE = "intake"
    CONTEXT_PREP = "context_prep"
    DRAFTING = "drafting"
    TECHNICAL_REVIEW = "technical_review"
    TONE_OPTIMIZATION = "tone_optimization"
    PUBLISH_PREP = "publish_prep"
    IN_REVIEW = "in_review"
    CHANGES_REQUESTED = "changes_requested"
    APPROVED = "approved"
    PUBLISHED = "published"
    FAILED = "failed"

class UserRole(str, Enum):
    CONTENT_CREATOR = "content_creator"
    TECHNICAL_REVIEWER = "technical_reviewer"
    DOCS_LEAD = "docs_lead"
    PUBLISHING_APPROVER = "publishing_approver"
    ADMIN = "admin"

class ContentJobCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    content_type: ContentType
    audience: str
    product_area: str
    target_channel: str
    expected_length: str = Field(default="medium (600-900 words)")
    owner: str
    review_owner: str = Field(default="staff-eng-reviewer@gitlab.com")
    raw_inputs: str = Field(..., min_length=10)
    source_links: List[str] = Field(default_factory=list)

class ContextPackRequest(BaseModel):
    job_id: str

class WorkflowRunRequest(BaseModel):
    job_id: str
    prompt_version: str = Field(default="v1.3-source-grounded")

class ReviewActionRequest(BaseModel):
    reviewer: str
    role: UserRole = UserRole.TECHNICAL_REVIEWER
    decision: str = Field(..., pattern="^(approve|request_changes|reject)$")
    comments: str
    edited_markdown: Optional[str] = None
    flagged_risks: List[str] = Field(default_factory=list)

class RefineStageRequest(BaseModel):
    stage: str = Field(..., pattern="^(technical_review|tone_optimization|publish_prep)$")
    reviewer_instructions: str = ""

class ExportRequest(BaseModel):
    job_id: str
    export_format: str = Field(default="markdown", pattern="^(markdown|gitlab_mr|cms_json)$")
    exported_by: str = "docs-lead@gitlab.com"
