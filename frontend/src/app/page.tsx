"use client";

import React, { useState, useEffect } from "react";
import {
  FileText, Cpu, CheckCircle2, AlertTriangle, RefreshCw,
  BookOpen, BarChart3, ShieldCheck, Sparkles, Clock, GitMerge,
  Layers, Lock, Unlock, History
} from "lucide-react";

const API_BASE = "https://gitlab-ai-content-engine-api-kbsz.onrender.com";

function normalizeMarkdownExport(markdown: string): string {
  const namedEntities: Record<string, string> = {
    amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: " "
  };

  let normalized = (markdown || "")
    .replace(/\r\n?/g, "\n")
    .replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (entity, code: string) => {
      if (code[0] === "#") {
        const value = code[1]?.toLowerCase() === "x"
          ? Number.parseInt(code.slice(2), 16)
          : Number.parseInt(code.slice(1), 10);
        return Number.isInteger(value) && value >= 0 && value <= 0x10ffff &&
          !(value >= 0xd800 && value <= 0xdfff)
          ? String.fromCodePoint(value)
          : entity;
      }
      return namedEntities[code.toLowerCase()] ?? entity;
    });

  // The API may return Markdown escaped for transport. Undo those escapes
  // before applying structural cleanup, including inside YAML and code fences.
  normalized = normalized
    .replace(/\\+([^\w\s])/g, "$1")
    .replace(/^([ \t]*)\*\*(#{1,6}[ \t]+.+?)\*\*[ \t]*$/gm, "$1$2")
    .replace(/\[([A-Z][A-Z0-9_-]*)\]\(\[([^\]]+)\]\((https?:\/\/[^)]+)\)\)/g, "[$1]($3)")
    .replace(/[ \t]+\n/g, "\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();

  // Guarantee a clean YAML frontmatter boundary when present.
  normalized = normalized.replace(/^\\?---[ \t]*\n/, "---\n");
  return normalized + "\n";
}


export default function GitLabContentEnginePage() {
  const [activeTab, setActiveTab] = useState<"intake" | "context" | "workflow" | "editor" | "library" | "dashboard">("intake");
  const [scenarios, setScenarios] = useState<any[]>([]);
  const [knowledgeBase, setKnowledgeBase] = useState<any[]>([]);
  const [jobs, setJobs] = useState<any[]>([]);
  const [activeJob, setActiveJob] = useState<any | null>(null);
  const [metrics, setMetrics] = useState<any | null>(null);
  const [loading, setLoading] = useState(false);
  const [statusBanner, setStatusBanner] = useState("");
  const [errorBanner, setErrorBanner] = useState("");

  const [form, setForm] = useState({
    title: "Per-cache fallback keys in GitLab CI/CD 16.0",
    content_type: "release_notes",
    audience: "DevOps Engineers & Platform Teams",
    product_area: "Verify:Pipeline Execution",
    target_channel: "https://gitlab.com",
    expected_length: "short (300-450 words)",
    owner: "pm-verify@gitlab.com",
    review_owner: "staff-eng-ci@gitlab.com",
    source_links: [
      "https://docs.gitlab.com/ci/caching/",
      "https://docs.gitlab.com/releases/16/gitlab-16-0-released/"
    ],
    raw_inputs: "Prepare a concise release note using only the attached official source references. Focus on the introduction of per-cache fallback keys, their ordered fallback behavior, and the documented maximum of five keys. Do not add claims about matrix-specific support, Runner version prerequisites, breaking changes, or later feature releases."
  });

  const [editedMarkdown, setEditedMarkdown] = useState("");
  const [reviewerName, setReviewerName] = useState("staff-eng-ci@gitlab.com");
  const [reviewerRole, setReviewerRole] = useState("technical_reviewer");
  const [reviewComment, setReviewComment] = useState("");
  const [refineGuidance, setRefineGuidance] = useState("");
  const [exportOutput, setExportOutput] = useState<any | null>(null);
  const [gitlabProjectUrl, setGitlabProjectUrl] = useState("");

  const selectJob = (job: any) => {
    setActiveJob(job);
    setEditedMarkdown(job?.current_draft?.markdown_body || "");
    setExportOutput(null);
  };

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
        if (!activeJob && jData.jobs?.length > 0) selectJob(jData.jobs[0]);
      }
      if (metRes.ok) setMetrics(await metRes.json());
    } catch {
      setErrorBanner("Cannot reach backend at " + API_BASE);
    }
  };

  useEffect(() => { fetchInitialData(); }, []);

  const loadScenario = (scenarioId: string) => {
    const found = scenarios.find((s) => s.id === scenarioId);
    if (!found) return;
    setForm({
      title: found.title, content_type: found.content_type, audience: found.audience,
      product_area: found.product_area, target_channel: found.target_channel,
      expected_length: found.expected_length, owner: found.owner,
      review_owner: found.review_owner, raw_inputs: found.raw_inputs,
      source_links: found.source_links || []
    });
    setStatusBanner(`Loaded sample scenario: ${found.label}`);
    setErrorBanner("");
  };

  const handleRunEndToEnd = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true); setErrorBanner("");
    setStatusBanner("Step 1/3: Creating content job...");
    try {
      const createRes = await fetch(`${API_BASE}/api/content-jobs`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...form,
          source_links: [...(form.source_links || []), ...(gitlabProjectUrl.trim() ? [gitlabProjectUrl.trim()] : [])]
        })
      });
      if (!createRes.ok) throw new Error("Failed to create content job.");
      const createdJob = await createRes.json();

      setStatusBanner("Step 2/3: Building RAG Context Pack...");
      const ctxRes = await fetch(`${API_BASE}/api/context-pack`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ job_id: createdJob.id })
      });
      if (!ctxRes.ok) throw new Error("Failed to build context pack.");

      setStatusBanner("Step 3/3: Running 5-Agent Pipeline...");
      const wfRes = await fetch(`${API_BASE}/api/agent-workflow/run`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ job_id: createdJob.id })
      });
      if (!wfRes.ok) throw new Error("Multi-agent workflow failed.");
      const completedJob = await wfRes.json();
      if (completedJob?.current_draft?.markdown_body) {
        completedJob.current_draft.markdown_body = normalizeMarkdownExport(completedJob.current_draft.markdown_body);
      }

      selectJob(completedJob);
      await fetchInitialData();
      setStatusBanner(`Generated review-ready draft (${completedJob.id})!`);
      setActiveTab("editor");
    } catch (err: any) {
      setErrorBanner(err.message || "Workflow error.");
    } finally {
      setLoading(false);
    }
  };

  const handleRefineStage = async (stage: string) => {
    if (!activeJob) return;
    setLoading(true); setErrorBanner("");
    try {
      const res = await fetch(`${API_BASE}/api/drafts/${activeJob.id}/refine`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ stage, reviewer_instructions: refineGuidance })
      });
      if (!res.ok) throw new Error("Stage refinement failed.");
      const updated = await res.json();
      if (updated?.current_draft?.markdown_body) {
        updated.current_draft.markdown_body = normalizeMarkdownExport(updated.current_draft.markdown_body);
      }
      selectJob(updated); await fetchInitialData(); setRefineGuidance("");
      setStatusBanner(`Reran '${stage}' stage successfully.`);
    } catch (err: any) { setErrorBanner(err.message); } finally { setLoading(false); }
  };

  const handleReviewDecision = async (decision: "approve" | "request_changes" | "reject") => {
    if (!activeJob) return;
    setLoading(true); setErrorBanner("");
    try {
      const res = await fetch(`${API_BASE}/api/drafts/${activeJob.id}/review`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          reviewer: reviewerName, role: reviewerRole, decision,
          comments: reviewComment || `Marked as ${decision}.`, edited_markdown: editedMarkdown
        })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Review blocked.");
      selectJob(data); await fetchInitialData(); setReviewComment("");
      setStatusBanner(`Review recorded: ${decision.toUpperCase()} by ${reviewerName}.`);
    } catch (err: any) { setErrorBanner(err.message); } finally { setLoading(false); }
  };

  const downloadExportedMarkdown = () => {
    if (!exportOutput?.content) return;
    const blob = new Blob([exportOutput.content], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    const filename = (exportOutput.target_repo_path || "approved-content.md").split("/").pop() || "approved-content.md";
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  };

  const handleExport = async (exportFormat: string) => {
    if (!activeJob) return;
    setLoading(true); setErrorBanner("");
    try {
      const res = await fetch(`${API_BASE}/api/publish/export`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ job_id: activeJob.id, export_format: exportFormat, exported_by: reviewerName })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Export blocked.");
      if (exportFormat === "markdown" && typeof data.content === "string") {
        data.content = normalizeMarkdownExport(data.content);
      }
      selectJob(data.job); await fetchInitialData(); setExportOutput(data);
      setStatusBanner(`Exported approved content as ${exportFormat.toUpperCase()}!`);
    } catch (err: any) { setErrorBanner(err.message); } finally { setLoading(false); }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans">
      <header className="border-b border-slate-800 bg-slate-900/90 sticky top-0 z-20 px-6 py-3 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-orange-600 flex items-center justify-center font-bold text-white shadow">GL</div>
          <div>
            <h1 className="text-base font-bold text-white">GitLab: AI Content &amp; Documentation Engine</h1>
            <p className="text-xs text-slate-400">Governed Multi-Agent Pipeline • Source-Grounded • Human-in-the-Loop</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          {jobs.length > 0 && (
            <select
              value={activeJob?.id || ""}
              onChange={(e) => { const f = jobs.find((j) => j.id === e.target.value); if (f) selectJob(f); }}
              className="bg-slate-800 border border-slate-700 text-xs rounded-lg px-3 py-1.5 text-slate-200"
            >
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>{j.id} — {j.title.slice(0, 38)} ({j.status})</option>
              ))}
            </select>
          )}
          {activeJob && (
            <span className="text-xs font-semibold px-2.5 py-1 rounded-full uppercase bg-indigo-500/20 text-indigo-300 border border-indigo-500/40">
              {activeJob.status.replace("_", " ")}
            </span>
          )}
        </div>
      </header>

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
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={`flex items-center gap-2 px-4 py-3 text-xs font-medium border-b-2 transition whitespace-nowrap ${
                activeTab === tab.id ? "border-orange-500 text-orange-400 bg-slate-900" : "border-transparent text-slate-400 hover:text-slate-200"
              }`}
            >
              <Icon className="w-4 h-4" />
              {tab.label}
            </button>
          );
        })}
      </nav>

      <div className="max-w-7xl mx-auto px-6 pt-4">
        {statusBanner && (
          <div className="mb-4 p-3 rounded-lg bg-emerald-950/70 border border-emerald-700/60 text-emerald-200 text-xs flex items-center justify-between">
            <span className="flex items-center gap-2"><Sparkles className="w-4 h-4 text-emerald-400" />{statusBanner}</span>
            <button onClick={() => setStatusBanner("")} className="text-emerald-400 hover:underline">Dismiss</button>
          </div>
        )}
        {errorBanner && (
          <div className="mb-4 p-3 rounded-lg bg-red-950/70 border border-red-700/60 text-red-200 text-xs flex items-center justify-between">
            <span className="flex items-center gap-2"><AlertTriangle className="w-4 h-4 text-red-400" />{errorBanner}</span>
            <button onClick={() => setErrorBanner("")} className="text-red-400 hover:underline">Dismiss</button>
          </div>
        )}
      </div>

      <main className="max-w-7xl mx-auto px-6 py-4 pb-16">
        {activeTab === "intake" && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 bg-slate-900 border border-slate-800 rounded-xl p-6">
              <h2 className="text-lg font-semibold text-white mb-1">Create Technical Content Job</h2>
              <p className="text-xs text-slate-400 mb-5">Submit merge request diffs, API specs, or release summaries to generate grounded GitLab content.</p>
              <form onSubmit={handleRunEndToEnd} className="space-y-4">
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">Content Title</label>
                  <input type="text" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white" />
                </div>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1">Content Type</label>
                    <select value={form.content_type} onChange={(e) => setForm({ ...form, content_type: e.target.value })} className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white">
                      <option value="release_notes">Release Notes</option>
                      <option value="technical_docs">Technical Documentation</option>
                      <option value="developer_blog">Developer Blog</option>
                      <option value="api_reference">API Reference</option>
                      <option value="onboarding_guide">Onboarding Guide</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1">Product Area</label>
                    <input type="text" required value={form.product_area} onChange={(e) => setForm({ ...form, product_area: e.target.value })} className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white" />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1">Target Audience</label>
                    <input type="text" required value={form.audience} onChange={(e) => setForm({ ...form, audience: e.target.value })} className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white" />
                  </div>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1">Target Channel</label>
                    <input type="text" required value={form.target_channel} onChange={(e) => setForm({ ...form, target_channel: e.target.value })} className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white" />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1">Content Owner</label>
                    <input type="text" required value={form.owner} onChange={(e) => setForm({ ...form, owner: e.target.value })} className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white" />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1">Assigned Reviewer</label>
                    <input type="text" required value={form.review_owner} onChange={(e) => setForm({ ...form, review_owner: e.target.value })} className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white" />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">GitLab Project URL (optional)</label>
                  <input
                    type="url"
                    value={gitlabProjectUrl}
                    onChange={(e) => setGitlabProjectUrl(e.target.value)}
                    placeholder="https://gitlab.com/group/project"
                    className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
                  />
                  <p className="text-[11px] text-slate-500 mt-1">Fetches recent commits and merge requests during context building. Public projects work without a token; private projects need GITLAB_TOKEN configured on the backend.</p>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">Raw Technical Inputs</label>
                  <textarea rows={6} required value={form.raw_inputs} onChange={(e) => setForm({ ...form, raw_inputs: e.target.value })} className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-xs font-mono text-slate-200" />
                </div>
                <button type="submit" disabled={loading} className="w-full py-2.5 px-4 rounded-lg bg-orange-600 hover:bg-orange-500 disabled:opacity-50 font-semibold text-sm text-white flex items-center justify-center gap-2">
                  {loading ? <><RefreshCw className="w-4 h-4 animate-spin" />Running Multi-Agent Pipeline...</> : <><Cpu className="w-4 h-4" />Build Context Pack &amp; Run 5-Agent Workflow</>}
                </button>
              </form>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-4">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2"><Sparkles className="w-4 h-4 text-orange-400" />1-Click Demo Scenarios</h3>
              <div className="space-y-2.5">
                {scenarios.map((sc) => (
                  <button key={sc.id} type="button" onClick={() => loadScenario(sc.id)} className="w-full text-left p-3 rounded-lg bg-slate-950 hover:bg-slate-800 border border-slate-800">
                    <div className="text-xs font-semibold text-orange-300">{sc.label}</div>
                    <div className="text-[11px] text-slate-400 mt-1">Type: {sc.content_type} • Area: {sc.product_area}</div>
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}

        {activeTab === "context" && (
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
            {!activeJob?.context_pack ? (
              <p className="text-sm text-slate-400">No active job yet. Submit a job in Tab 1 to inspect its RAG Context Pack.</p>
            ) : (
              <div className="space-y-6">
                <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-4">
                  <div>

                    <h2 className="text-lg font-semibold text-white">Structured Context Pack — {activeJob.id}</h2>
                    <p className="text-xs text-slate-400">{activeJob.context_pack.normalized_summary}</p>
                  </div>
                  <div className="px-3 py-1.5 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs font-semibold">
                    Evidence coverage estimate (heuristic only): {Number.isFinite(Number(activeJob.context_pack.source_confidence)) ? Math.round(Number(activeJob.context_pack.source_confidence) * 100) + "%" : "Not available"}
                  </div>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div className="bg-slate-950 border border-slate-800 rounded-lg p-4">
                    <h3 className="text-xs font-semibold uppercase text-slate-400 mb-1">Claims Provided in Intake</h3>
                    <p className="text-[11px] text-amber-300 mb-3">These statements are not independently verified facts.</p>
                    <ul className="space-y-2 text-xs text-slate-200">
                      {activeJob.context_pack.extracted_technical_facts.map((f: string, idx: number) => (
                        <li key={idx} className="flex items-start gap-2"><CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" /><span>{f}</span></li>
                      ))}
                    </ul>
                  </div>
                  <div className="bg-slate-950 border border-slate-800 rounded-lg p-4">
                    <h3 className="text-xs font-semibold uppercase text-slate-400 mb-3">Detected Gaps &amp; Ambiguities</h3>
                    {activeJob.context_pack.identified_gaps.length === 0 ? (
                      <p className="text-xs text-amber-300">No automated gap was detected. This does not mean the claims have been verified; human source review is still required.</p>
                    ) : (
                      <ul className="space-y-2 text-xs text-amber-200">
                        {activeJob.context_pack.identified_gaps.map((g: string, idx: number) => (
                          <li key={idx} className="flex items-start gap-2"><AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" /><span>{g}</span></li>
                        ))}
                      </ul>
                    )}
                  </div>
                </div>
                <div className="bg-slate-950 border border-slate-800 rounded-lg p-4">
                  <h3 className="text-xs font-semibold uppercase text-slate-400 mb-2">Source-backed reference facts</h3>
                  <p className="text-[11px] text-amber-300 mb-3">Curated official-source snapshots, not a live documentation crawl. Open the source and verify it before approval.</p>
                  {(activeJob.context_pack.verified_reference_facts || []).length === 0 ? (
                    <p className="text-xs text-slate-400">No curated source-backed technical facts were retrieved for this request.</p>
                  ) : (
                    <ul className="space-y-2 text-xs text-slate-200">
                      {activeJob.context_pack.verified_reference_facts.map((fact: any, idx: number) => (
                        <li key={idx}>
                          <span>{fact.claim} [{fact.source_id}] </span>
                          <a className="text-sky-400 underline" href={fact.source_url} target="_blank" rel="noreferrer">Open official source</a>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
                {(activeJob.context_pack.gitlab_project_contexts || []).length > 0 && (
                  <div className="bg-slate-950 border border-slate-800 rounded-lg p-4 space-y-3">
                    <div>
                      <h3 className="text-xs font-semibold uppercase text-slate-300">Live GitLab Repository Activity</h3>
                      <p className="text-[11px] text-amber-300 mt-1">Fetched from the GitLab API. Commit messages and MR titles are contributor-written context, not verified technical facts.</p>
                    </div>
                    {activeJob.context_pack.gitlab_project_contexts.map((repoContext: any) => (
                      <div key={repoContext.project.id} className="space-y-2">
                        <a className="text-xs font-semibold text-sky-400 underline" href={repoContext.project.web_url} target="_blank" rel="noreferrer">{repoContext.project.path_with_namespace}</a>
                        <p className="text-[11px] text-slate-400">Default branch: {repoContext.project.default_branch || "Not specified"} · {repoContext.commits.length} commits · {repoContext.merge_requests.length} merge requests</p>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                          <div>
                            <p className="text-[10px] uppercase text-slate-500 mb-1">Recent commits</p>
                            {repoContext.commits.map((commit: any) => (
                              <a key={commit.short_id} className="block text-[11px] text-slate-300 hover:text-sky-400 truncate" href={commit.web_url} target="_blank" rel="noreferrer">{commit.short_id} · {commit.title}</a>
                            ))}
                          </div>
                          <div>
                            <p className="text-[10px] uppercase text-slate-500 mb-1">Recent merge requests</p>
                            {repoContext.merge_requests.map((mr: any) => (
                              <a key={mr.iid} className="block text-[11px] text-slate-300 hover:text-sky-400 truncate" href={mr.web_url} target="_blank" rel="noreferrer">!{mr.iid} · {mr.title} ({mr.state})</a>
                            ))}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
                <div>
                  <h3 className="text-xs font-semibold uppercase text-slate-400 mb-3">Retrieved technical references (lexical ranking only)</h3>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    {activeJob.context_pack.retrieved_references.map((ref: any) => (
                      <div key={ref.source_id} className="bg-slate-950 border border-slate-800 rounded-lg p-4">
                        <div className="flex items-center justify-between text-xs font-semibold text-orange-400 mb-1">
                          <span>{ref.source_id}</span><span>{Number.isFinite(Number(ref.relevance_score)) ? Math.round(Number(ref.relevance_score) * 100) + "% lexical relevance" : "Score unavailable"}</span>
                        </div>
                        <div className="text-xs font-medium text-white mb-1">{ref.title}</div>
                        <p className="text-[11px] text-slate-400">{ref.snippet}</p>
                        {ref.source_url && <a className="mt-2 inline-block text-[11px] text-sky-400 underline" href={ref.source_url} target="_blank" rel="noreferrer">Open source</a>}
                        <p className="mt-2 text-[10px] text-amber-300">Relevance is not evidence of factual accuracy.</p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === "workflow" && (
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-6">
            {!activeJob?.current_draft ? (
              <p className="text-sm text-slate-400">Run a content job in Tab 1 to inspect the 5-agent execution trace.</p>
            ) : (
              <>
                <div>
                  <h2 className="text-lg font-semibold text-white">5-Agent Sequential Workflow Execution Trace</h2>
                  <p className="text-xs text-slate-400">Prompt Version: {activeJob.current_draft.publishing_metadata?.prompt_version} • Mode: {activeJob.current_draft.publishing_metadata?.execution_mode}</p>
                </div>
                <div className="space-y-3">
                  {(activeJob.current_draft.stage_logs || []).map((log: any, idx: number) => (
                    <div key={idx} className="flex flex-wrap items-center justify-between gap-4 p-4 rounded-lg bg-slate-950 border border-slate-800">
                      <div className="flex items-center gap-3">
                        <span className="w-6 h-6 rounded-full bg-emerald-500/20 text-emerald-300 text-xs flex items-center justify-center font-bold">{idx + 1}</span>
                        <div>
                          <div className="text-sm font-semibold text-white capitalize">{log.agent.replace("_", " ")} Agent</div>
                          <div className="text-xs text-slate-400">{log.summary}</div>
                        </div>
                      </div>
                      <div className="flex items-center gap-3 text-xs">
                        <span className="text-slate-400 flex items-center gap-1"><Clock className="w-3.5 h-3.5" /> {log.duration_ms}ms</span>
                        <span className="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 font-medium">{log.status}</span>
                      </div>
                    </div>
                  ))}
                </div>
                <div className="p-4 rounded-lg bg-slate-950 border border-slate-800 space-y-3">
                  <h3 className="text-xs font-semibold uppercase text-slate-300">Selective Stage Rerun</h3>
                  <input type="text" placeholder="Optional reviewer instruction..." value={refineGuidance} onChange={(e) => setRefineGuidance(e.target.value)} className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white" />
                  <div className="flex flex-wrap gap-2">
                    <button onClick={() => handleRefineStage("technical_review")} disabled={loading} className="px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white">Rerun Technical Reviewer</button>
                    <button onClick={() => handleRefineStage("tone_optimization")} disabled={loading} className="px-3 py-1.5 rounded-lg bg-purple-600 hover:bg-purple-500 text-xs font-medium text-white">Rerun Tone Optimizer</button>
                    <button onClick={() => handleRefineStage("publish_prep")} disabled={loading} className="px-3 py-1.5 rounded-lg bg-teal-600 hover:bg-teal-500 text-xs font-medium text-white">Rerun Publishing Prep</button>
                  </div>
                </div>
              </>
            )}
          </div>
        )}

        {activeTab === "editor" && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {!activeJob?.current_draft ? (
              <div className="lg:col-span-3 bg-slate-900 border border-slate-800 rounded-xl p-6 text-sm text-slate-400">No draft generated yet. Run a content job in Tab 1 first.</div>
            ) : (
              <>
                <div className="lg:col-span-2 bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h2 className="text-base font-semibold text-white">Draft Editor ({activeJob.current_draft.version})</h2>
                      <p className="text-xs text-slate-400">Target Path: <code>{activeJob.current_draft.publishing_metadata?.target_repo_path}</code></p>
                    </div>
                    <div className="flex items-center gap-2 text-xs">
                      <span className="px-2.5 py-1 rounded bg-emerald-500/20 text-emerald-300 font-semibold">Draft readiness: {activeJob.current_draft.quality_metrics?.overall_quality_score}%</span>
                      <span className="px-2.5 py-1 rounded bg-blue-500/20 text-blue-300 font-semibold">Citations: {activeJob.current_draft.quality_metrics?.unique_citations_count}</span>
                    </div>
                  </div>
                  {activeJob.current_draft.quality_metrics && (
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 rounded-lg bg-slate-950 border border-slate-800 p-3">
                      {[
                        { label: "Citation coverage", value: activeJob.current_draft.quality_metrics.citation_completeness_score },
                        { label: "Structure", value: activeJob.current_draft.quality_metrics.structure_score },
                        { label: "Source-backed claims", value: activeJob.current_draft.quality_metrics.source_grounding_score }
                      ].map((metric) => (
                        <div key={metric.label} className="rounded bg-slate-900 p-2">
                          <div className="text-[10px] uppercase text-slate-500">{metric.label}</div>
                          <div className="text-sm font-semibold text-slate-100">{metric.value ?? "—"}%</div>
                        </div>
                      ))}
                      <div className="sm:col-span-3 text-[11px] text-slate-400">
                        Supported claims: {activeJob.current_draft.quality_metrics.verified_claims_supported ?? "—"} / {activeJob.current_draft.quality_metrics.verified_claims_total ?? "—"}
                        {" • "}Required sources cited: {activeJob.current_draft.quality_metrics.required_sources_cited ?? "—"} / {activeJob.current_draft.quality_metrics.required_sources_total ?? "—"}
                        {" • "}Risk deduction: {activeJob.current_draft.quality_metrics.risk_penalty_points ?? "—"} points
                      </div>
                      <p className="sm:col-span-3 text-[10px] leading-relaxed text-slate-500">{activeJob.current_draft.quality_metrics.scoring_note || "Score reflects draft readiness checks, not a factual-accuracy probability."}</p>
                    </div>
                  )}
                  <textarea rows={20} value={editedMarkdown} onChange={(e) => setEditedMarkdown(e.target.value)} className="w-full bg-slate-950 border border-slate-700 rounded-lg p-4 text-xs font-mono text-slate-100 leading-relaxed" />
                </div>
                <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-5">
                  <div>
                    <h3 className="text-xs font-semibold uppercase text-slate-400 mb-2">Technical Risk &amp; Grounding Flags</h3>
                    {(activeJob.current_draft.technical_risk_flags || []).length === 0 ? (
                      <div className="p-2.5 rounded bg-emerald-950/60 border border-emerald-700/40 text-xs text-emerald-300">Hallucination Guard Passed — All claims grounded.</div>
                    ) : (
                      <ul className="space-y-2 text-xs text-amber-200">
                        {activeJob.current_draft.technical_risk_flags.map((flag: string, i: number) => (
                          <li key={i} className="p-2.5 rounded bg-amber-950/50 border border-amber-700/40">{flag}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                  <div className="border-t border-slate-800 pt-4 space-y-3">
                    <h3 className="text-xs font-semibold uppercase text-slate-400">Human Approval Gate</h3>
                    <div className="grid grid-cols-2 gap-2">
                      <input type="text" value={reviewerName} onChange={(e) => setReviewerName(e.target.value)} className="bg-slate-950 border border-slate-700 rounded px-2.5 py-1.5 text-xs text-white" />
                      <select value={reviewerRole} onChange={(e) => setReviewerRole(e.target.value)} className="bg-slate-950 border border-slate-700 rounded px-2.5 py-1.5 text-xs text-white">
                        <option value="technical_reviewer">Technical Reviewer</option>
                        <option value="docs_lead">Docs Lead</option>
                        <option value="publishing_approver">Publishing Approver</option>

                        <option value="content_creator">Content Creator (Blocked)</option>
                      </select>
                    </div>
                    <textarea rows={3} placeholder="Reviewer notes..." value={reviewComment} onChange={(e) => setReviewComment(e.target.value)} className="w-full bg-slate-950 border border-slate-700 rounded p-2.5 text-xs text-white" />
                    <div className="grid grid-cols-2 gap-2">
                      <button onClick={() => handleReviewDecision("approve")} disabled={loading} className="py-2 px-3 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white">Approve Draft</button>
                      <button onClick={() => handleReviewDecision("request_changes")} disabled={loading} className="py-2 px-3 rounded-lg bg-amber-600 hover:bg-amber-500 text-xs font-semibold text-white">Request Changes</button>
                    </div>
                  </div>
                  <div className="border-t border-slate-800 pt-4 space-y-2">
                    <h3 className="text-xs font-semibold uppercase text-slate-400 flex items-center gap-1.5">
                      {activeJob.status === "approved" || activeJob.status === "published" ? <Unlock className="w-3.5 h-3.5 text-emerald-400" /> : <Lock className="w-3.5 h-3.5 text-amber-400" />}
                      Publishing Export
                    </h3>
                    <div className="grid grid-cols-2 gap-2">
                      <button onClick={() => handleExport("markdown")} disabled={loading} className="py-2 px-3 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-medium text-white">Export Markdown</button>
                      <button onClick={() => handleExport("gitlab_mr")} disabled={loading} className="py-2 px-3 rounded-lg bg-orange-600 hover:bg-orange-500 text-xs font-medium text-white flex items-center justify-center gap-1"><GitMerge className="w-3.5 h-3.5" /> GitLab MR</button>
                    </div>
                    {exportOutput && (
                      <div className="p-3 rounded bg-slate-950 border border-emerald-700/50 space-y-3">
                        <div className="text-[11px] text-emerald-300 font-mono">
                          Markdown export prepared: {exportOutput.target_repo_path}
                        </div>
                        <button
                          onClick={downloadExportedMarkdown}
                          disabled={!exportOutput.content}
                          className="py-2 px-3 rounded-lg bg-emerald-700 hover:bg-emerald-600 disabled:opacity-50 text-xs font-medium text-white"
                        >
                          Download Markdown
                        </button>
                        <details className="text-xs text-slate-300">
                          <summary className="cursor-pointer">Preview exported Markdown</summary>
                          <pre className="mt-2 max-h-96 overflow-auto whitespace-pre-wrap rounded bg-slate-900 p-3 text-[11px] text-slate-200">{exportOutput.content}</pre>
                        </details>
                      </div>
                    )}
                  </div>
                </div>
              </>
            )}
          </div>
        )}

        {activeTab === "library" && (
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-4">
            <h2 className="text-lg font-semibold text-white">GitLab Style Guides &amp; Reference Knowledge Base</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {knowledgeBase.map((item) => (
                <div key={item.id} className="p-4 rounded-lg bg-slate-950 border border-slate-800">
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className="font-mono font-semibold text-orange-400">{item.id}</span>
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 uppercase text-[10px]">{item.category}</span>
                  </div>
                  <div className="text-sm font-semibold text-white mb-1">{item.title}</div>
                  <p className="text-xs text-slate-400">{item.content}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === "dashboard" && (
          <div className="space-y-6">
            {metrics && (
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="bg-slate-900 border border-slate-800 rounded-xl p-4"><div className="text-xs text-slate-400">Total Content Jobs</div><div className="text-2xl font-bold text-white mt-1">{metrics.total_jobs}</div></div>
                <div className="bg-slate-900 border border-slate-800 rounded-xl p-4"><div className="text-xs text-slate-400">Approved / Published</div><div className="text-2xl font-bold text-emerald-400 mt-1">{metrics.approved_or_published}</div></div>
                <div className="bg-slate-900 border border-slate-800 rounded-xl p-4"><div className="text-xs text-slate-400">Avg Quality Score</div><div className="text-2xl font-bold text-orange-400 mt-1">{metrics.avg_quality_score == null ? "—" : `${metrics.avg_quality_score}%`}</div></div>
                <div className="bg-slate-900 border border-slate-800 rounded-xl p-4"><div className="text-xs text-slate-400">Governance Gate</div><div className="text-xs font-semibold text-emerald-300 mt-2">{metrics.governance_enforcement}</div></div>
              </div>
            )}
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
              <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2"><History className="w-4 h-4 text-orange-400" />Governance Audit Trail</h3>
              {!activeJob?.audit_logs ? (
                <p className="text-xs text-slate-400">Select or create a content job to view its audit trail.</p>
              ) : (
                <div className="space-y-2">
                  {activeJob.audit_logs.map((entry: any, idx: number) => (
                    <div key={idx} className="flex flex-wrap items-center justify-between gap-2 p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs">
                      <div className="flex items-center gap-2">
                        <span className="px-2 py-0.5 rounded bg-orange-500/20 text-orange-300 font-mono font-semibold">{entry.action}</span>
                        <span className="text-slate-200">{entry.detail}</span>
                      </div>
                      <div className="text-slate-500 font-mono text-[11px]">{entry.actor} • {entry.timestamp}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
