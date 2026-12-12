import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { AlertTriangle, Download, FileText, RefreshCw, Save } from "lucide-react";
import { api, downloadBlob, extractApiError } from "../../lib/api";
import type { CandidateDetail } from "../../types";
import {
  Badge,
  Button,
  Card,
  Input,
  LoadingState,
  Select,
  Textarea,
  useToast,
} from "../../components/ui";

const STAGES = ["new", "reviewing", "shortlisted", "interview", "offer", "rejected", "hired"];

export function CandidateDetailPage() {
  const { id } = useParams();
  const { toast } = useToast();
  const [candidate, setCandidate] = useState<CandidateDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [skillsInput, setSkillsInput] = useState("");
  const [notes, setNotes] = useState("");
  const [stage, setStage] = useState("new");
  const [saving, setSaving] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const resp = await api.get<CandidateDetail>(`/candidates/${id}`);
      setCandidate(resp.data);
      setSkillsInput(resp.data.skills.map((s) => s.canonical_name).join(", "));
      setNotes(resp.data.recruiter_notes || "");
      setStage(resp.data.hiring_stage);
    } catch (err) {
      toast(extractApiError(err), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [id]);

  const saveStageAndNotes = async () => {
    if (!candidate) return;
    setSaving(true);
    try {
      await api.patch(`/candidates/${candidate.id}/stage`, { hiring_stage: stage, notes });
      toast("Hiring stage & notes saved", "success");
      load();
    } catch (err) {
      toast(extractApiError(err), "error");
    } finally {
      setSaving(false);
    }
  };

  const saveSkillsCorrection = async () => {
    if (!candidate) return;
    setSaving(true);
    try {
      const skills = skillsInput
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      await api.put(`/candidates/${candidate.id}/skills`, { skills });
      toast("Candidate skills updated", "success");
      load();
    } catch (err) {
      toast(extractApiError(err), "error");
    } finally {
      setSaving(false);
    }
  };

  const handleReprocess = async (resumeId: number) => {
    try {
      await api.post(`/resumes/${resumeId}/reprocess`);
      toast("Resume reprocessed", "success");
      load();
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  if (loading || !candidate) return <LoadingState label="Loading candidate profile..." />;

  const primaryResume = candidate.resumes.find((r) => r.is_primary) || candidate.resumes[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold text-slate-900">{candidate.full_name}</h1>
            <Badge variant="info" className="capitalize">{candidate.hiring_stage}</Badge>
          </div>
          <p className="text-sm text-slate-500 mt-1">
            {candidate.headline || "Headline not extracted"} • {candidate.location || "Location unknown"}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {primaryResume && (
            <>
              <Button
                variant="outline"
                size="sm"
                onClick={() =>
                  downloadBlob(`/resumes/${primaryResume.id}/download`, primaryResume.original_filename)
                }
              >
                <FileText className="h-4 w-4" /> Original Resume
              </Button>
              <Button variant="outline" size="sm" onClick={() => handleReprocess(primaryResume.id)}>
                <RefreshCw className="h-4 w-4" /> Reprocess
              </Button>
            </>
          )}
          <Button
            size="sm"
            onClick={() =>
              downloadBlob(`/candidates/${candidate.id}/report/pdf`, `candidate_${candidate.id}_report.pdf`)
            }
          >
            <Download className="h-4 w-4" /> PDF Report
          </Button>
        </div>
      </div>

      {candidate.uncertain_fields_json.length > 0 && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 flex items-start gap-3 text-sm text-amber-900">
          <AlertTriangle className="h-5 w-5 text-amber-600 shrink-0 mt-0.5" />
          <div>
            <b>Fields requiring verification:</b> {candidate.uncertain_fields_json.join(", ")}. AI
            CareerMatch does not invent missing resume fields.
          </div>
        </div>
      )}

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <Card>
            <h2 className="font-semibold text-slate-900 mb-3">Contact &amp; Extracted Evidence</h2>
            <div className="grid sm:grid-cols-2 gap-3 text-sm">
              <div><span className="text-slate-500">Email:</span> {candidate.email || "Unknown"}</div>
              <div><span className="text-slate-500">Phone:</span> {candidate.phone || "Unknown"}</div>
              <div><span className="text-slate-500">Experience:</span> {candidate.total_experience_years ?? "Unknown"} yrs</div>
              <div><span className="text-slate-500">Work Mode Pref:</span> {candidate.preferred_work_mode}</div>
              {candidate.linkedin_url && (
                <div className="truncate"><span className="text-slate-500">LinkedIn:</span> {candidate.linkedin_url}</div>
              )}
              {candidate.github_url && (
                <div className="truncate"><span className="text-slate-500">GitHub:</span> {candidate.github_url}</div>
              )}
            </div>
            {candidate.experience_evidence && (
              <p className="mt-3 text-xs text-slate-500 bg-slate-50 rounded-lg p-2.5">
                <b>Experience Evidence:</b> {candidate.experience_evidence}
              </p>
            )}
            {candidate.summary && (
              <div className="mt-4">
                <div className="text-xs font-semibold uppercase text-slate-500 mb-1">Summary</div>
                <p className="text-sm text-slate-700 whitespace-pre-line">{candidate.summary}</p>
              </div>
            )}
          </Card>

          <Card>
            <h2 className="font-semibold text-slate-900 mb-3">Extracted Skills (Editable)</h2>
            <div className="flex flex-wrap gap-1.5 mb-4">
              {candidate.skills.map((s) => (
                <Badge key={s.id} variant={s.is_verified ? "success" : "info"}>
                  {s.canonical_name} • {s.category}
                </Badge>
              ))}
            </div>
            <div className="flex gap-2">
              <Input
                value={skillsInput}
                onChange={(e) => setSkillsInput(e.target.value)}
                placeholder="Comma-separated skills..."
              />
              <Button variant="outline" onClick={saveSkillsCorrection} loading={saving}>
                <Save className="h-4 w-4" /> Save Skills
              </Button>
            </div>
          </Card>

          <Card>
            <h2 className="font-semibold text-slate-900 mb-3">Work Experience</h2>
            {candidate.work_experience.length === 0 ? (
              <p className="text-sm text-slate-500">No structured work experience detected.</p>
            ) : (
              <div className="space-y-4">
                {candidate.work_experience.map((exp) => (
                  <div key={exp.id} className="border-l-2 border-brand-200 pl-4">
                    <div className="font-semibold text-slate-900">{exp.job_title}</div>
                    <div className="text-xs text-slate-500">
                      {exp.company_name} • {exp.start_date || "?"} – {exp.end_date || "?"}
                    </div>
                    {exp.description && (
                      <p className="mt-1 text-sm text-slate-600 whitespace-pre-line">{exp.description}</p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card>
            <h2 className="font-semibold text-slate-900 mb-3">Education, Projects &amp; Certifications</h2>
            <div className="space-y-4 text-sm">
              <div>
                <div className="text-xs font-semibold uppercase text-slate-500 mb-1">Education</div>
                {candidate.education.length === 0 ? (
                  <p className="text-slate-500">None extracted</p>
                ) : (
                  candidate.education.map((edu) => (
                    <div key={edu.id} className="py-1">
                      <b>{edu.degree || "Degree"}</b> {edu.field_of_study || ""} — {edu.institution}{" "}
                      ({edu.end_year || "Year unknown"})
                    </div>
                  ))
                )}
              </div>
              {candidate.projects.length > 0 && (
                <div>
                  <div className="text-xs font-semibold uppercase text-slate-500 mb-1">Projects</div>
                  {candidate.projects.map((p) => (
                    <div key={p.id} className="py-1">
                      <b>{p.title}:</b> {p.description}
                    </div>
                  ))}
                </div>
              )}
              {candidate.certifications.length > 0 && (
                <div>
                  <div className="text-xs font-semibold uppercase text-slate-500 mb-1">Certifications</div>
                  {candidate.certifications.map((c) => (
                    <div key={c.id} className="py-1">
                      {c.name} {c.issuer ? `— ${c.issuer}` : ""}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </Card>
        </div>

        <div className="space-y-6">
          <Card>
            <h2 className="font-semibold text-slate-900 mb-3">Hiring Decision &amp; Notes</h2>
            <div className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">Hiring Stage</label>
                <Select value={stage} onChange={(e) => setStage(e.target.value)}>
                  {STAGES.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </Select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">Recruiter Notes</label>
                <Textarea
                  rows={5}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Interview feedback, strengths, follow-up notes..."
                />
              </div>
              <Button onClick={saveStageAndNotes} loading={saving} className="w-full">
                Save Decision
              </Button>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
