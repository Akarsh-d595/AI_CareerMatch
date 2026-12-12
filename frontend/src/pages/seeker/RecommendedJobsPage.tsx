import React, { useEffect, useState } from "react";
import {
  Bookmark,
  Check,
  ExternalLink,
  EyeOff,
  Sparkles,
  ThumbsDown,
  ThumbsUp,
} from "lucide-react";
import { api, extractApiError } from "../../lib/api";
import type { JobRecommendation } from "../../types";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  LoadingState,
  ScoreBar,
  Select,
  useToast,
} from "../../components/ui";

export function RecommendedJobsPage() {
  const { toast } = useToast();
  const [recs, setRecs] = useState<JobRecommendation[]>([]);
  const [loading, setLoading] = useState(true);
  const [categoryFilter, setCategoryFilter] = useState("");
  const [workModeFilter, setWorkModeFilter] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = {};
      if (categoryFilter) params.category = categoryFilter;
      if (workModeFilter) params.work_mode = workModeFilter;
      const resp = await api.get<JobRecommendation[]>("/jobs/recommended", { params });
      setRecs(resp.data);
    } catch (err) {
      toast(extractApiError(err), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [categoryFilter, workModeFilter]);

  const toggleSave = async (item: JobRecommendation) => {
    try {
      if (item.is_saved) {
        await api.delete(`/jobs/${item.job.id}/save`);
        toast("Removed from saved jobs", "info");
      } else {
        await api.post(`/jobs/${item.job.id}/save`, {});
        toast("Job saved!", "success");
      }
      setRecs((prev) =>
        prev.map((r) => (r.job.id === item.job.id ? { ...r, is_saved: !r.is_saved } : r))
      );
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  const markApplied = async (item: JobRecommendation) => {
    try {
      await api.post("/applications", {
        job_listing_id: item.job.id,
        status: "Applied",
        notes: "Marked as applied from recommended jobs",
      });
      toast(`Tracked application for ${item.job.title}`, "success");
      setRecs((prev) =>
        prev.map((r) => (r.job.id === item.job.id ? { ...r, is_applied: true } : r))
      );
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  const hideJob = async (jobId: number) => {
    try {
      await api.post(`/jobs/${jobId}/hide`);
      setRecs((prev) => prev.filter((r) => r.job.id !== jobId));
      toast("Recommendation hidden", "info");
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  const sendFeedback = async (jobId: number, feedback_type: "relevant" | "not_relevant") => {
    try {
      await api.post(`/jobs/${jobId}/feedback`, { feedback_type });
      toast("Feedback saved—recommendations updated", "success");
      load();
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Recommended Jobs</h1>
          <p className="text-sm text-slate-500">
            Ranked using exact skill matching, synonym normalization, TF-IDF, and semantic embeddings.
          </p>
        </div>
        <div className="flex gap-2">
          <Select value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)} className="w-44">
            <option value="">All Match Tiers</option>
            <option value="Excellent Match">Excellent Match</option>
            <option value="Good Match">Good Match</option>
            <option value="Potential Match">Potential Match</option>
          </Select>
          <Select value={workModeFilter} onChange={(e) => setWorkModeFilter(e.target.value)} className="w-36">
            <option value="">All Modes</option>
            <option value="remote">Remote</option>
            <option value="hybrid">Hybrid</option>
            <option value="onsite">On-site</option>
          </Select>
        </div>
      </div>

      {loading ? (
        <LoadingState label="Scoring job recommendations..." />
      ) : recs.length === 0 ? (
        <EmptyState
          icon={<Sparkles className="h-7 w-7" />}
          title="No matching jobs found"
          description="Try clearing filters or uploading your resume with more details."
        />
      ) : (
        <div className="space-y-4">
          {recs.map((rec) => (
            <Card key={rec.job.id} className="space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-lg font-bold text-slate-900">{rec.job.title}</h2>
                    <Badge
                      variant={
                        rec.category === "Excellent Match"
                          ? "success"
                          : rec.category === "Good Match"
                          ? "info"
                          : "warning"
                      }
                    >
                      {rec.category} • {rec.overall_score.toFixed(0)}%
                    </Badge>
                    {rec.job.is_sample ? (
                      <Badge variant="warning">Sample Listing</Badge>
                    ) : (
                      <Badge variant="success">Live Job Link</Badge>
                    )}
                  </div>
                  <p className="text-sm text-slate-600 mt-0.5">
                    {rec.job.company} • {rec.job.location} ({rec.job.work_mode}) •{" "}
                    {rec.job.salary_text || "Salary not provided"}
                  </p>
                  <p className="text-xs text-slate-400 mt-0.5">
                    Source: {rec.job.source_name} • Posted{" "}
                    {rec.job.posted_at ? new Date(rec.job.posted_at).toLocaleDateString() : "Recently"}
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <Button size="sm" variant="outline" onClick={() => toggleSave(rec)}>
                    <Bookmark className="h-3.5 w-3.5" /> {rec.is_saved ? "Saved" : "Save"}
                  </Button>
                  <Button
                    size="sm"
                    variant={rec.is_applied ? "secondary" : "outline"}
                    disabled={rec.is_applied}
                    onClick={() => markApplied(rec)}
                  >
                    <Check className="h-3.5 w-3.5" /> {rec.is_applied ? "Applied" : "Mark Applied"}
                  </Button>
                  <a href={rec.job.application_url} target="_blank" rel="noreferrer">
                    <Button size="sm">
                      Apply <ExternalLink className="h-3.5 w-3.5" />
                    </Button>
                  </a>
                </div>
              </div>

              <p className="text-sm text-slate-700">{rec.job.description}</p>

              <div className="grid grid-cols-2 sm:grid-cols-6 gap-3">
                <ScoreBar label="Req Skills" score={rec.required_skill_score} />
                <ScoreBar label="Semantic" score={rec.semantic_score} />
                <ScoreBar label="Experience" score={rec.experience_score} />
                <ScoreBar label="Pref Skills" score={rec.preferred_skill_score} />
                <ScoreBar label="Education" score={rec.education_score} />
                <ScoreBar label="Location" score={rec.location_score} />
              </div>

              <div className="flex flex-wrap gap-4 text-xs">
                <div>
                  <span className="font-semibold text-emerald-700">Matching Skills: </span>
                  {rec.matched_skills.length ? rec.matched_skills.join(", ") : "None"}
                </div>
                <div>
                  <span className="font-semibold text-rose-700">Missing Skills: </span>
                  {rec.missing_skills.length ? rec.missing_skills.join(", ") : "None"}
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-100 text-xs text-slate-500">
                <span>{rec.explanation}</span>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => sendFeedback(rec.job.id, "relevant")}
                    className="inline-flex items-center gap-1 hover:text-emerald-600"
                    title="Relevant match"
                  >
                    <ThumbsUp className="h-3.5 w-3.5" /> Relevant
                  </button>
                  <button
                    onClick={() => sendFeedback(rec.job.id, "not_relevant")}
                    className="inline-flex items-center gap-1 hover:text-rose-600"
                    title="Not relevant"
                  >
                    <ThumbsDown className="h-3.5 w-3.5" /> Not Relevant
                  </button>
                  <button
                    onClick={() => hideJob(rec.job.id)}
                    className="inline-flex items-center gap-1 hover:text-slate-900"
                    title="Hide recommendation"
                  >
                    <EyeOff className="h-3.5 w-3.5" /> Hide
                  </button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
