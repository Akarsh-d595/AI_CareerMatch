import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, Info, Target, XCircle } from "lucide-react";
import { api, extractApiError } from "../../lib/api";
import type { JobDescription, MatchBreakdown } from "../../types";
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

export function CandidateMatchingPage() {
  const { toast } = useToast();
  const [jobs, setJobs] = useState<JobDescription[]>([]);
  const [selectedJobId, setSelectedJobId] = useState<string>("");
  const [matches, setMatches] = useState<MatchBreakdown[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.get<JobDescription[]>("/jobs").then((res) => {
      setJobs(res.data);
      if (res.data.length > 0) {
        setSelectedJobId(String(res.data[0].id));
      }
    });
  }, []);

  const runMatching = async (jobIdStr: string) => {
    if (!jobIdStr) return;
    setLoading(true);
    try {
      const resp = await api.get<MatchBreakdown[]>(`/matching/candidates/${jobIdStr}`);
      setMatches(resp.data);
    } catch (err) {
      toast(extractApiError(err), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (selectedJobId) runMatching(selectedJobId);
  }, [selectedJobId]);

  const updateStage = async (candidateId: number, hiring_stage: string) => {
    try {
      await api.patch(`/candidates/${candidateId}/stage`, { hiring_stage });
      setMatches((prev) =>
        prev.map((m) => (m.candidate_id === candidateId ? { ...m, candidate_stage: hiring_stage } : m))
      );
      toast(`Candidate marked as ${hiring_stage}`, "success");
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Candidate Matching</h1>
          <p className="text-sm text-slate-500">
            Transparent multi-factor compatibility scoring against your job descriptions.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Select
            value={selectedJobId}
            onChange={(e) => setSelectedJobId(e.target.value)}
            className="w-72"
          >
            {jobs.map((j) => (
              <option key={j.id} value={j.id}>{j.title}</option>
            ))}
          </Select>
          <Button onClick={() => runMatching(selectedJobId)} disabled={!selectedJobId}>
            Re-Score All
          </Button>
        </div>
      </div>

      <div className="rounded-xl border border-brand-200 bg-brand-50/70 p-3.5 flex items-start gap-2.5 text-xs text-brand-900">
        <Info className="h-4 w-4 text-brand-600 shrink-0 mt-0.5" />
        <span>
          Compatibility scores reflect transparent alignment with stated job requirements—not a
          probability of getting hired. No candidate is ever automatically rejected by AI.
        </span>
      </div>

      {loading ? (
        <LoadingState label="Computing compatibility scores..." />
      ) : matches.length === 0 ? (
        <EmptyState
          icon={<Target className="h-7 w-7" />}
          title="No candidate matches yet"
          description="Upload candidate resumes and create a job description to rank candidates."
        />
      ) : (
        <div className="space-y-4">
          {matches.map((m, idx) => (
            <Card key={m.candidate_id} className="space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="flex items-center gap-2.5">
                    <span className="text-xs font-bold text-slate-400">#{idx + 1}</span>
                    <Link
                      to={`/recruiter/candidates/${m.candidate_id}`}
                      className="text-lg font-bold text-slate-900 hover:text-brand-600"
                    >
                      {m.candidate_name || `Candidate #${m.candidate_id}`}
                    </Link>
                    <Badge
                      variant={
                        m.category === "Excellent Match"
                          ? "success"
                          : m.category === "Good Match"
                          ? "info"
                          : "warning"
                      }
                    >
                      {m.category}
                    </Badge>
                    <Badge variant="outline" className="capitalize">
                      Stage: {m.candidate_stage || "new"}
                    </Badge>
                  </div>
                  <p className="text-xs text-slate-500 mt-1">
                    {m.candidate_headline || "Headline not stated"} •{" "}
                    {m.candidate_experience_years ?? "Unknown"} yrs experience
                  </p>
                </div>

                <div className="flex items-center gap-3">
                  <div className="text-right">
                    <div className="text-2xl font-bold text-brand-700">{m.overall_score.toFixed(1)}%</div>
                    <div className="text-[11px] text-slate-500">Compatibility</div>
                  </div>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => updateStage(m.candidate_id, "shortlisted")}
                  >
                    <CheckCircle2 className="h-4 w-4 text-emerald-600" /> Shortlist
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => updateStage(m.candidate_id, "rejected")}
                  >
                    <XCircle className="h-4 w-4 text-rose-600" /> Reject
                  </Button>
                </div>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-5 gap-4">
                <ScoreBar label="Required Skills" score={m.required_skill_score} />
                <ScoreBar label="Preferred Skills" score={m.preferred_skill_score} />
                <ScoreBar label="Semantic Fit" score={m.semantic_score} />
                <ScoreBar label="Experience" score={m.experience_score} />
                <ScoreBar label="Education" score={m.education_score} />
              </div>

              <div className="grid md:grid-cols-2 gap-3 text-xs">
                <div>
                  <span className="font-semibold text-emerald-700">Matched Required: </span>
                  {m.matched_skills.length ? m.matched_skills.join(", ") : "None"}
                </div>
                <div>
                  <span className="font-semibold text-rose-700">Missing Required: </span>
                  {m.missing_skills.length ? m.missing_skills.join(", ") : "None"}
                </div>
              </div>
              <p className="text-xs text-slate-600 bg-slate-50 rounded-xl p-3">{m.explanation}</p>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
