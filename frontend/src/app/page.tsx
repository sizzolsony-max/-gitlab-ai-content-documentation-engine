"use client";

import React, { useState, useEffect } from "react";
import {
  FileText, Cpu, CheckCircle2, AlertTriangle, Send, RefreshCw,
  BookOpen, BarChart3, ShieldCheck, Sparkles, Clock, GitMerge,
  Layers, ChevronRight, Lock, Unlock, History, Search
} from "lucide-react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000";

export default function GitLabContentEnginePage() {
  const [activeTab, setActiveTab] = useState<
    "intake" | "context" | "workflow" | "editor" | "library" | "dashboard"
  >("intake");

  const [scenarios, setScenarios] = useState<any[]>([]);
  const [knowledgeBase, setKnowledgeBase] = useState<any[]>([]);
  const [jobs, setJobs] = useState<any[]>([]);
  const [activeJob, setActiveJob] = useState<any | null>(null);
  const [metrics, setMetrics] = useState<any | null>(null);
  const [loading, setLoading] = useState(false);
  const [statusBanner, setStatusBanner] = useState<string>("");
  const [errorBanner, setErrorBanner] = useState<string>("");

  // Intake Form State
  const [form, setForm] = useState({
    title: "Accelerated Matrix Build Caching in GitLab CI/CD 17.8",
    content_type: "release_notes",
    audience: "DevOps Engineers & Platform Teams",
    product_area: "Verify:Pipeline Execution",
    target_channel: "https://gitlab.com",
    expected_length: "short (300-450 words)",
    owner: "pm-verify@gitlab.com",
    review_owner: "staff-eng-ci@gitlab.com",
    raw_inputs:
      "MR !148920 Summary: Added `cache:fallback_keys` support for parallel:matrix jobs in .gitlab-ci.yml.\nTier Availability: GitLab Premium and Ultimate (GitLab.com and Self-Managed).\nTechnical Detail: Up to 5 fallback keys can be defined under `cache:fallback_keys`.\nBreaking Changes: None. Requires GitLab Runner 17.8 or later."
  });

  // Review & Editor State
  const [editedMarkdown, setEditedMarkdown] = useState("");
  const [reviewerName, setReviewerName] = useState("staff-eng-ci@gitlab.com");
  const [reviewerRole, setReviewerRole] = useState("technical_reviewer");
  const [reviewComment, setReviewComment] = useState("");
  const [refineGuidance, setRefineGuidance] = useState("");
  const [exportOutput, setExportOutput] = useState<any | null>(null);

  const fetchInitialData = async () => {
    try {
      const [kbRes, jobsRes, metRes] = await Promise.all([
        fetch(`${API_BASE}/api/knowledge`),
        fetch(`${API_BASE}/api/content-jobs`),
        fetch(`${API_BASE}/api/metrics`)
      ]);
      if (kbRes.ok) {
        const kbData = await kbRes.json();
        setScenarios(kbData.demo_scenarios || []);
        setKnowledgeBase(kbData.knowledge_base || []);
      }
      if (jobsRes.ok) {
        const jData = await jobsRes.json();
        setJobs(jData.jobs || []);
        if (!activeJob && jData.jobs?.length > 0) {
          selectJob(jData.jobs[0]);
        }
      }
      if (metRes.ok) {
        setMetrics(await metRes.json());
      }
    } catch {
      setErrorBanner("Cannot reach backend at " + API_BASE + ". Ensure FastAPI is running on port 8000.");
    }
  };

  useEffect(() => {
    fetchInitialData();
  }, []);

  const selectJob = (job: any) => {
    setActiveJob(job);
    setEditedMarkdown(job?.current_draft?.markdown_body || "");
    setExportOutput(null);
  };

  const loadScenario = (scenarioId: string) => {
    const found = scenarios.find((s) => s.id === scenarioId);
    if (!found) return;
    setForm({
      title: found.title,
      content_type: found.content_type,
      audience: found.audience,
      product_area: found.product_area,
      target_channel: found.target_channel,
      expected_length: found.expected_length,
      owner: found.owner,
      review_owner: found.review_owner,
      raw_inputs: found.raw_inputs
    });
    setStatusBanner(`Loaded sample scenario: ${found.label}`);
    setErrorBanner("");
  };

  const handleRunEndToEnd = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setErrorBanner("");
    setStatusBanner("Step 1/3: Creating content job & validating metadata...");
    try {
      const createRes = await fetch(`${API_BASE}/api/content-jobs`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form)
      });
      if (!createRes.ok) throw new Error("Failed to create content job.");
      const createdJob = await createRes.json();

      setStatusBanner("Step 2/3: Building RAG Context Pack & retrieving GitLab style rules...");
      const ctxRes = await fetch(`${API_BASE}/api/context-pack`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ job_id: createdJob.id })
      });
      if (!ctxRes.ok) throw new Error("Failed to build context pack.");

      setStatusBanner("Step 3/3: Running 5-Agent CrewAI Pipeline (Reader → Writer → Reviewer → Tone → Publisher)...");
      const wfRes = await fetch(`${API_BASE}/api/agent-workflow/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ job_id: createdJob.id })
      });
      if (!wfRes.ok) throw new Error("Multi-agent workflow execution failed.");
      const completedJob = await wfRes.json();

      selectJob(completedJob);
      await fetchInitialData();
      setStatusBanner(`Generated review-ready draft (${completedJob.id})! Ready for human verification.`);
      setActiveTab("editor");
    } catch (err: any) {
      setErrorBanner(err.message || "Workflow error occurred.");
    } finally {
      setLoading(false);
    }
  };

  const handleRefineStage = async (stage: string) => {
    if (!activeJob) return;
    setLoading(true);
    setErrorBanner("");
    try {
      const res = await fetch(`${API_BASE}/api/drafts/${activeJob.id}/refine`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ stage, reviewer_instructions: refineGuidance })
      });
      if (!res.ok) throw new Error("Stage refinement failed.");
      const updated = await res.json();
      selectJob(updated);
      await fetchInitialData();
      setRefineGuidance("");
      setStatusBanner(`Reran '${stage}' agent stage and created new version.`);
    } catch (err: any) {
      setErrorBanner(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleReviewDecision = async (decision: "approve" | "request_changes" | "reject") => {
    if (!activeJob) return;
    setLoading(true);
    setErrorBanner("");
    try {
      const res = await fetch(`${API_BASE}/api/drafts/${activeJob.id}/review`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          reviewer: reviewerName,
          role: reviewerRole,
          decision,
          comments: reviewComment || `Marked as ${decision} via Review Workspace.`,
          edited_markdown: editedMarkdown
        })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Review action blocked.");
      selectJob(data);
      await fetchInitialData();
      setReviewComment("");
      setStatusBanner(`Review recorded: ${decision.toUpperCase()} by ${reviewerName}.`);
    } catch (err: any) {
      setErrorBanner(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleExport = async (exportFormat: string) => {
    if (!activeJob) return;
    setLoading(true);
    setErrorBanner("");
    try {
      const res = await fetch(`${API_BASE}/api/publish/export`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          job_id: activeJob.id,
          export_format: exportFormat,
          exported_by: reviewerName
        })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Export blocked by governance gate.");
      setExportOutput(data);
      selectJob(data.job);
      await fetchInitialData();
      setStatusBanner(`Exported approved content as ${exportFormat.toUpperCase()}!`);
    } catch (err: any) {
      setErrorBanner(err.message);
    } finally {
      setLoading(false);
    }
  };
    return (
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans">
      {/* Top Navigation Header */}
      <header className="border-b border-slate-800 bg-slate-900/90 sticky top-0 z-20 px-6 py-3 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-orange-600 flex items-center justify-center font-bold text-white shadow">
            GL
          </div>
          <div>
            <h1 className="text-base font-bold text-white tracking-tight">
              GitLab: AI Content &amp; Documentation Engine
            </h1>
            <p className="text-xs text-slate-400">
              Governed Multi-Agent Pipeline • Source-Grounded • Human-in-the-Loop
            </p>
          </div>
        </div>

        {/* Job Selector & Status Pill */}
        <div className="flex items-center gap-3">
          {jobs.length > 0 && (
            <select
              value={activeJob?.id || ""}
              onChange={(e) => {
                const found = jobs.find((j) => j.id === e.target.value);
                if (found) selectJob(found);
              }}
              className="bg-slate-800 border border-slate-700 text-xs rounded-lg px-3 py-1.5 text-slate-200"
            >
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.id} — {j.title.slice(0, 38)} ({j.status})
                </option>
              ))}
            </select>
          )}
          {activeJob && (
            <span
              className={`text-xs font-semibold px-2.5 py-1 rounded-full uppercase ${
                activeJob.status === "approved" || activeJob.status === "published"
                  ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
                  : activeJob.status === "changes_requested"
                  ? "bg-amber-500/20 text-amber-300 border border-amber-500/40"
                  : "bg-indigo-500/20 text-indigo-300 border border-indigo-500/40"
              }`}
            >
              {activeJob.status.replace("_", " ")}
            </span>
          )}
        </div>
      </header>

      {/* 6 Product Surfaces Navigation Tabs */}
      <nav className="border-b border-slate-800 bg-slate-900/50 px-6 flex gap-2 overflow-x-auto">
        {[
          { id: "intake", label: "1. Content Intake", icon: FileText },
          { id: "context", label: "2. Context Builder (RAG)", icon: Layers },
          { id: "workflow", label: "3. Agent Workflow Console", icon: Cpu },
          { id: "editor", label: "4. Review-Ready Draft Editor", icon: ShieldCheck },
          { id: "library", label: "5. Style & Knowledge Library", icon: BookOpen },
          { id: "dashboard", label: "6. Publishing Ops Dashboard", icon: BarChart3 }
        ].map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={`flex items-center gap-2 px-4 py-3 text-xs font-medium border-b-2 transition whitespace-nowrap ${
                active
                  ? "border-orange-500 text-orange-400 bg-slate-900"
                  : "border-transparent text-slate-400 hover:text-slate-200"
              }`}
            >
              <Icon className="w-4 h-4" />
              {tab.label}
            </button>
          );
        })}
      </nav>

      {/* Status & Error Banners */}
      <div className="max-w-7xl mx-auto px-6 pt-4">
        {statusBanner && (
          <div className="mb-4 p-3 rounded-lg bg-emerald-950/70 border border-emerald-700/60 text-emerald-200 text-xs flex items-center justify-between">
            <span className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-emerald-400" />
              {statusBanner}
            </span>
            <button onClick={() => setStatusBanner("")} className="text-emerald-400 hover:underline">
              Dismiss
            </button>
          </div>
        )}
        {errorBanner && (
          <div className="mb-4 p-3 rounded-lg bg-red-950/70 border border-red-700/60 text-red-200 text-xs flex items-center justify-between">
            <span className="flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-red-400" />
              {errorBanner}
            </span>
            <button onClick={() => setErrorBanner("")} className="text-red-400 hover:underline">
              Dismiss
            </button>
          </div>
        )}
      </div>

      {/* Main Content Surface Container */}
      <main className="max-w-7xl mx-auto px-6 py-4 pb-16">
        {/* SURFACE 1: CONTENT INTAKE WORKSPACE */}
        {activeTab === "intake" && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 bg-slate-900 border border-slate-800 rounded-xl p-6">
              <h2 className="text-lg font-semibold text-white mb-1">Create Technical Content Job</h2>
              <p className="text-xs text-slate-400 mb-5">
                Submit merge request diffs, API specs, or release summaries to generate grounded, review-ready GitLab content.
              </p>

              <form onSubmit={handleRunEndToEnd} className="space-y-4">
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">Content Title</label>
                  <input
                    type="text"
                    required
                    value={form.title}
                    onChange={(e) => setForm({ ...form, title: e.target.value })}
                    className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
                  />
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1">Content Type</label>
                    <select
                      value={form.content_type}
                      onChange={(e) => setForm({ ...form, content_type: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
                    >
                      <option value="release_notes">Release Notes</option>
                      <option value="technical_docs">Technical Documentation</option>
                      <option value="developer_blog">Developer Blog</option>
                      <option value="api_reference">API Reference</option>
                      <option value="onboarding_guide">Onboarding Guide</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1">Product Area</label>
                    <input
                      type="text"
                      required
                      value={form.product_area}
                      onChange={(e) => setForm({ ...form, product_area: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1">Target Audience</label>
                    <input
                      type="text"
                      required
                      value={form.audience}
                      onChange={(e) => setForm({ ...form, audience: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1">Target Channel</label>
                    <input
                      type="text"
                      required
                      value={form.target_channel}
                      onChange={(e) => setForm({ ...form, target_channel: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1">Content Owner</label>
                    <input
                      type="text"
                      required
                      value={form.owner}
                      onChange={(e) => setForm({ ...form, owner: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1">Assigned Reviewer</label>
                    <input
                      type="text"
                      required
                      value={form.review_owner}
                      onChange={(e) => setForm({ ...form, review_owner: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">
                    Raw Technical Inputs (MR Diffs, API Specs, Release Notes, Engineering Context)
                  </label>
                  <textarea
                    rows={6}
                    required
