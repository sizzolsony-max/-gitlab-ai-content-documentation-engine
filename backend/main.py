import os
import uuid
import json
import re
from html import unescape
from datetime import datetime
from typing import List, Optional, Dict, Any
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, String, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from dotenv import load_dotenv

from backend.schemas import (
    ContentJobCreate,
    ContextPackRequest,
    WorkflowRunRequest,
    ReviewActionRequest,
    RefineStageRequest,
    ExportRequest,
    JobStatus,
    UserRole
)
from ai.crew import GitLabMultiAgentEngine
from ai.evaluator import evaluate_draft_quality
from data.knowledge_seed import GITLAB_KNOWLEDGE_BASE, DEMO_SCENARIOS
from backend.gitlab_publisher import GitLabPublishingError, create_documentation_merge_request

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./gitlab_content_engine.db")
# Render may provide postgres://; SQLAlchemy 2 uses the explicit psycopg 3 dialect.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

_engine_options = {"pool_pre_ping": True}
if DATABASE_URL.startswith("sqlite"):
    _engine_options["connect_args"] = {"check_same_thread": False}
engine = create_engine(DATABASE_URL, **_engine_options)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class ContentJobModel(Base):
    __tablename__ = "content_jobs"
    id = Column(String, primary_key=True, index=True)
    title = Column(String, nullable=False)
    content_type = Column(String, nullable=False)
    audience = Column(String, nullable=False)
    product_area = Column(String, nullable=False)
    target_channel = Column(String, nullable=False)
    expected_length = Column(String, default="medium")
    owner = Column(String, nullable=False)
    review_owner = Column(String, nullable=False)
    raw_inputs = Column(Text, nullable=False)
    source_links_json = Column(Text, default="[]")
    status = Column(String, default=JobStatus.INTAKE.value)
    context_pack_json = Column(Text, nullable=True)
    current_draft_json = Column(Text, nullable=True)
    versions_json = Column(Text, default="[]")
    reviews_json = Column(Text, default="[]")
    audit_logs_json = Column(Text, default="[]")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="GitLab AI Content & Documentation Engine API",
    version="1.0.0",
    description="Governed five-stage content workflow, source grounding, human review, and approved export preparation."
)

# Restrict browser origins instead of combining wildcard CORS with credentials.
# Set FRONTEND_ORIGINS to a comma-separated allowlist in the deployment environment.
_default_origins = "https://gitlab-ai-content-documentation-eng-henna.vercel.app,https://gitlab-ai-content-documenta-git-2ac731-sizzolsony-maxs-projects.vercel.app,http://localhost:3000"
_allowed_origins = [
    origin.strip().rstrip("/")
    for origin in os.getenv("FRONTEND_ORIGINS", _default_origins).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

ai_engine = GitLabMultiAgentEngine()

def _normalize_markdown_export(markdown: str) -> str:
    """Return clean Markdown at the API boundary, not only in the browser."""
    value = unescape((markdown or "").replace("\r\n", "\n").replace("\r", "\n"))
    value = re.sub(r"\\+([^\w\s])", r"\1", value)
    value = re.sub(r"(?m)^([ \t]*)\*\*(#{1,6}[ \t]+.+?)\*\*[ \t]*$", r"\1\2", value)
    value = re.sub(
        r"\[([A-Z][A-Z0-9_-]*)\]\(\[([^\]]+)\]\((https?://[^)]+)\)\)",
        r"[\1](\3)",
        value,
    )
    value = re.sub(r"[ \t]+\n", "\n", value)
    value = re.sub(r"\n{3,}", "\n\n", value).strip()
    value = re.sub(r"^\\?---[ \t]*\n", "---\n", value)
    return value + "\n"


def _append_audit(job: ContentJobModel, actor: str, action: str, detail: str) -> None:
    logs = json.loads(job.audit_logs_json or "[]")
    logs.append({
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "actor": actor,
        "action": action,
        "detail": detail
    })
    job.audit_logs_json = json.dumps(logs)
    job.updated_at = datetime.utcnow()

def _serialize_job(job: ContentJobModel) -> Dict[str, Any]:
    return {
        "id": job.id,
        "title": job.title,
        "content_type": job.content_type,
        "audience": job.audience,
        "product_area": job.product_area,
        "target_channel": job.target_channel,
        "expected_length": job.expected_length,
        "owner": job.owner,
        "review_owner": job.review_owner,
        "raw_inputs": job.raw_inputs,
        "source_links": json.loads(job.source_links_json or "[]"),
        "status": job.status,
        "context_pack": json.loads(job.context_pack_json) if job.context_pack_json else None,
        "current_draft": json.loads(job.current_draft_json) if job.current_draft_json else None,
        "versions": json.loads(job.versions_json or "[]"),
        "reviews": json.loads(job.reviews_json or "[]"),
        "audit_logs": json.loads(job.audit_logs_json or "[]"),
        "created_at": job.created_at.isoformat() + "Z",
        "updated_at": job.updated_at.isoformat() + "Z"
    }

@app.get("/api/health")
def health_check():
    return {"status": "healthy", "service": "gitlab-ai-content-engine", "version": "1.0.0"}

@app.get("/api/knowledge")
def get_knowledge_and_scenarios():
    return {"knowledge_base": GITLAB_KNOWLEDGE_BASE, "demo_scenarios": DEMO_SCENARIOS}

@app.get("/api/content-jobs")
def list_content_jobs():
    db = SessionLocal()
    try:
        jobs = db.query(ContentJobModel).order_by(ContentJobModel.created_at.desc()).all()
        return {"jobs": [_serialize_job(j) for j in jobs]}
    finally:
        db.close()

@app.post("/api/content-jobs")
def create_content_job(payload: ContentJobCreate):
    db = SessionLocal()
    try:
        job_id = f"JOB-{uuid.uuid4().hex[:8].upper()}"
        job = ContentJobModel(
            id=job_id,
            title=payload.title,
            content_type=payload.content_type.value,
            audience=payload.audience,
            product_area=payload.product_area,
            target_channel=payload.target_channel,
            expected_length=payload.expected_length,
            owner=payload.owner,
            review_owner=payload.review_owner,
            raw_inputs=payload.raw_inputs,
            source_links_json=json.dumps(payload.source_links),
            status=JobStatus.INTAKE.value
        )
        _append_audit(job, payload.owner, "JOB_CREATED", f"Created {payload.content_type.value} request for {payload.product_area}.")
        db.add(job)
        db.commit()
        db.refresh(job)
        return _serialize_job(job)
    finally:
        db.close()
@app.post("/api/context-pack")
def build_context_pack(payload: ContextPackRequest):
    db = SessionLocal()
    try:
        job = db.query(ContentJobModel).filter(ContentJobModel.id == payload.job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Content job not found")

        serialized = _serialize_job(job)
        context_pack = ai_engine.build_context_pack(serialized)

        job.context_pack_json = json.dumps(context_pack)
        job.status = JobStatus.CONTEXT_PREP.value
        _append_audit(
            job,
            "context_reader_agent",
            "CONTEXT_PACK_BUILT",
            f"Normalized {len(context_pack['extracted_technical_facts'])} facts; source confidence {context_pack['source_confidence']}."
        )
        db.commit()
        db.refresh(job)
        return _serialize_job(job)
    finally:
        db.close()

@app.post("/api/agent-workflow/run")
def run_agent_workflow(payload: WorkflowRunRequest):
    db = SessionLocal()
    try:
        job = db.query(ContentJobModel).filter(ContentJobModel.id == payload.job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Content job not found")

        serialized = _serialize_job(job)
        context_pack = serialized["context_pack"] or ai_engine.build_context_pack(serialized)
        job.context_pack_json = json.dumps(context_pack)

        draft_output = ai_engine.run_full_workflow(serialized, context_pack)
        # Normalize at generation time so malformed transport escapes never enter
        # the persisted draft, review editor, approval record, or export.
        draft_output["markdown_body"] = _normalize_markdown_export(draft_output.get("markdown_body", ""))
        versions = json.loads(job.versions_json or "[]")
        version_num = len(versions) + 1
        draft_record = {
            "version": f"v{version_num}",
            "created_at": datetime.utcnow().isoformat() + "Z",
            "trigger": "full_five_stage_workflow",
            **draft_output
        }
        versions.append(draft_record)

        job.current_draft_json = json.dumps(draft_record)
        job.versions_json = json.dumps(versions)
        job.status = JobStatus.IN_REVIEW.value
        _append_audit(
            job,
            "five_stage_workflow",
            "DRAFT_GENERATED",
            f"Generated {draft_record['version']} via five-stage workflow (Quality: {draft_output['quality_metrics']['overall_quality_score']}%)."
        )
        db.commit()
        db.refresh(job)
        return _serialize_job(job)
    finally:
        db.close()

@app.get("/api/content-jobs/{job_id}")
def get_content_job(job_id: str):
    db = SessionLocal()
    try:
        job = db.query(ContentJobModel).filter(ContentJobModel.id == job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Content job not found")
        return _serialize_job(job)
    finally:
        db.close()

@app.post("/api/drafts/{job_id}/review")
def review_draft(job_id: str, payload: ReviewActionRequest):
    db = SessionLocal()
    try:
        job = db.query(ContentJobModel).filter(ContentJobModel.id == job_id).first()
        if not job or not job.current_draft_json:
            raise HTTPException(status_code=404, detail="Draft not found for this job")

        if payload.role == UserRole.CONTENT_CREATOR and payload.decision == "approve":
            raise HTTPException(
                status_code=403,
                detail="RBAC Policy: Content creators cannot self-approve final drafts. Requires Technical Reviewer, Docs Lead, or Approver."
            )

        current_draft = json.loads(job.current_draft_json)
        # Always normalize the stored draft, even when the reviewer did not edit it.
        current_draft["markdown_body"] = _normalize_markdown_export(current_draft.get("markdown_body", ""))
        if payload.edited_markdown and payload.edited_markdown.strip():
            # Normalize editor content before persisting a reviewed version. This
            # prevents transport-escaped Markdown from becoming the approved source.
            current_draft["markdown_body"] = _normalize_markdown_export(payload.edited_markdown)
            versions = json.loads(job.versions_json or "[]")
            edited_record = {
                **current_draft,
                "version": f"v{len(versions) + 1}-human-edit",
                "created_at": datetime.utcnow().isoformat() + "Z",
                "trigger": f"manual_edit_by_{payload.reviewer}"
            }
            versions.append(edited_record)
            job.versions_json = json.dumps(versions)
            current_draft = edited_record

        reviews = json.loads(job.reviews_json or "[]")
        reviews.append({
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "reviewer": payload.reviewer,
            "role": payload.role.value,
            "decision": payload.decision,
            "comments": payload.comments,
            "flagged_risks": payload.flagged_risks
        })

        if payload.decision == "approve":
            job.status = JobStatus.APPROVED.value
            current_draft["markdown_body"] = current_draft["markdown_body"].replace(
                "review_status: pending_human_approval",
                f"review_status: approved_by_{payload.reviewer}"
            )
        elif payload.decision == "request_changes":
            job.status = JobStatus.CHANGES_REQUESTED.value
        else:
            job.status = JobStatus.FAILED.value

        job.current_draft_json = json.dumps(current_draft)
        job.reviews_json = json.dumps(reviews)
        _append_audit(
            job,
            payload.reviewer,
            f"REVIEW_{payload.decision.upper()}",
            f"Decision: {payload.decision} ({payload.role.value}). Notes: {payload.comments}"
        )
        db.commit()
        db.refresh(job)
        return _serialize_job(job)
    finally:
        db.close()

@app.post("/api/drafts/{job_id}/refine")
def refine_draft_stage(job_id: str, payload: RefineStageRequest):
    db = SessionLocal()
    try:
        job = db.query(ContentJobModel).filter(ContentJobModel.id == job_id).first()
        if not job or not job.current_draft_json:
            raise HTTPException(status_code=404, detail="Draft not found for refinement")

        serialized = _serialize_job(job)
        updated_draft = ai_engine.refine_stage(
            job=serialized,
            context_pack=serialized["context_pack"],
            current_draft=serialized["current_draft"],
            stage=payload.stage,
            reviewer_guidance=payload.reviewer_instructions
        )
        versions = json.loads(job.versions_json or "[]")
        updated_draft["version"] = f"v{len(versions) + 1}-rerun-{payload.stage}"
        updated_draft["created_at"] = datetime.utcnow().isoformat() + "Z"
        updated_draft["trigger"] = f"selective_rerun_{payload.stage}"
        versions.append(updated_draft)

        job.current_draft_json = json.dumps(updated_draft)
        job.versions_json = json.dumps(versions)
        job.status = JobStatus.IN_REVIEW.value
        _append_audit(
            job,
            payload.stage,
            "STAGE_RERUN_COMPLETED",
            f"Reran {payload.stage} stage with instructions: {payload.reviewer_instructions or 'Standard style/accuracy pass'}."
        )
        db.commit()
        db.refresh(job)
        return _serialize_job(job)
    finally:
        db.close()

@app.post("/api/publish/export")
def export_approved_content(payload: ExportRequest):
    db = SessionLocal()
    try:
        job = db.query(ContentJobModel).filter(ContentJobModel.id == payload.job_id).first()
        if not job or not job.current_draft_json:
            raise HTTPException(status_code=404, detail="Content job not found")

        if job.status not in [JobStatus.APPROVED.value, JobStatus.PUBLISHED.value]:
            raise HTTPException(
                status_code=403,
                detail="Governance Gate Blocked Export: Draft must pass human approval before publishing export."
            )

        draft = json.loads(job.current_draft_json)
        job.status = JobStatus.PUBLISHED.value
        _append_audit(
            job,
            payload.exported_by,
            "PUBLISHED_EXPORT",
            f"Exported approved draft ({draft['version']}) as {payload.export_format}."
        )
        db.commit()
        db.refresh(job)

        return {
            "status": "exported",
            "export_format": payload.export_format,
            "target_repo_path": draft["publishing_metadata"]["target_repo_path"],
            "mr_title": f"Docs: {job.title}",
            "content": _normalize_markdown_export(draft["markdown_body"]),
            "job": _serialize_job(job)
        }
    finally:
        db.close()

@app.post("/api/publish/gitlab-mr")
def publish_gitlab_merge_request(payload: ExportRequest):
    """Create a branch, commit the approved document, and open a GitLab merge request."""
    db = SessionLocal()
    try:
        job = db.query(ContentJobModel).filter(ContentJobModel.id == payload.job_id).first()
        if not job or not job.current_draft_json:
            raise HTTPException(status_code=404, detail="Content job or draft not found")
        # A successful Markdown export advances the job to PUBLISHED. That
        # state still represents a human-approved draft, so it must remain
        # eligible for the optional GitLab MR publisher.
        if job.status not in [JobStatus.APPROVED.value, JobStatus.PUBLISHED.value]:
            raise HTTPException(
                status_code=403,
                detail="Governance Gate Blocked Publishing: a human-approved draft is required before creating a GitLab merge request."
            )
        draft = json.loads(job.current_draft_json)
        try:
            result = create_documentation_merge_request(
                title=job.title,
                markdown=_normalize_markdown_export(draft.get("markdown_body", "")),
                target_path=draft.get("publishing_metadata", {}).get("target_repo_path", ""),
                job_id=job.id,
            )
        except GitLabPublishingError as exc:
            status_code = 503 if "not configured" in str(exc).lower() else 502
            raise HTTPException(status_code=status_code, detail=str(exc)) from exc

        _append_audit(
            job,
            payload.exported_by,
            "GITLAB_MERGE_REQUEST_CREATED",
            f"Created GitLab merge request {result.get('merge_request_iid')} at {result.get('merge_request_url')}.",
        )
        db.commit()
        db.refresh(job)
        return {**result, "job": _serialize_job(job)}
    finally:
        db.close()


@app.post("/api/drafts/{job_id}/evaluate")
def evaluate_existing_draft(job_id: str):
    """Re-score the persisted draft without changing its content or workflow status."""
    db = SessionLocal()
    try:
        job = db.query(ContentJobModel).filter(ContentJobModel.id == job_id).first()
        if not job or not job.current_draft_json:
            raise HTTPException(status_code=404, detail="Draft not found for this job")
        if not job.context_pack_json:
            raise HTTPException(status_code=409, detail="Context pack is required before evaluating a draft")

        draft = json.loads(job.current_draft_json)
        context_pack = json.loads(job.context_pack_json)
        markdown = _normalize_markdown_export(draft.get("markdown_body", ""))
        risk_flags = draft.get("technical_risk_flags") or []
        metrics = evaluate_draft_quality(
            markdown,
            job.raw_inputs or "",
            context_pack,
            risk_flags,
        )

        # Persist only the fresh metrics and evaluation timestamp. Do not replace
        # the approved Markdown, version history, reviews, or job status.
        draft["quality_metrics"] = metrics
        draft["quality_evaluated_at"] = datetime.utcnow().isoformat() + "Z"
        job.current_draft_json = json.dumps(draft)
        _append_audit(
            job,
            "quality_evaluator",
            "DRAFT_QUALITY_EVALUATED",
            f"Re-evaluated existing draft {draft.get('version', 'unknown')} without changing workflow status.",
        )
        db.commit()
        db.refresh(job)
        return {
            "job_id": job.id,
            "status": job.status,
            "draft_version": draft.get("version"),
            "quality_metrics": metrics,
            "content_unchanged": True,
            "workflow_status_unchanged": True,
        }
    finally:
        db.close()


@app.get("/api/metrics")
def get_operations_metrics():
    db = SessionLocal()
    try:
        jobs = db.query(ContentJobModel).all()
        total = len(jobs)
        approved = sum(1 for j in jobs if j.status in [JobStatus.APPROVED.value, JobStatus.PUBLISHED.value])
        in_review = sum(1 for j in jobs if j.status in [JobStatus.IN_REVIEW.value, JobStatus.CHANGES_REQUESTED.value])
        rework = sum(1 for j in jobs if j.status == JobStatus.CHANGES_REQUESTED.value)

        quality_scores = []
        for j in jobs:
            if j.current_draft_json:
                d = json.loads(j.current_draft_json)
                q = d.get("quality_metrics", {}).get("overall_quality_score")
                if q is not None:
                    quality_scores.append(float(q))

        avg_quality = round(sum(quality_scores) / len(quality_scores), 1) if quality_scores else None
        rework_rate = round((rework / total) * 100, 1) if total > 0 else 0.0

        return {
            "total_jobs": total,
            "approved_or_published": approved,
            "pending_human_review": in_review,
            "rework_rate_percent": rework_rate,
            "avg_quality_score": avg_quality,
            "avg_generation_seconds": None,
            "governance_enforcement": "ACTIVE (Human Sign-Off Mandatory)"
        }
    finally:
        db.close()
