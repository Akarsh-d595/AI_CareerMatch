import React, { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Save } from "lucide-react";
import { api, extractApiError } from "../../lib/api";
import type { CandidateDetail } from "../../types";
import { Badge, Button, Card, Input, LoadingState, useToast } from "../../components/ui";

export function ResumeAnalysisPage() {
  const { toast } = useToast();
  const [profile, setProfile] = useState<CandidateDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [skillsInput, setSkillsInput] = useState("");
  const [saving, setSaving] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const resp = await api.get<CandidateDetail>("/candidates/me/profile");
      setProfile(resp.data);
      setSkillsInput(resp.data.skills.map((s) => s.canonical_name).join(", "));
    } catch (err) {
      toast(extractApiError(err), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const saveSkills = async () => {
    if (!profile) return;
    setSaving(true);
    try {
      const skills = skillsInput.split(",").map((s) => s.trim()).filter(Boolean);
      await api.put(`/candidates/${profile.id}/skills`, { skills });
      toast("Skills updated and job matches refreshed!", "success");
      load();
    } catch (err) {
      toast(extractApiError(err), "error");
    } finally {
      setSaving(false);
    }
  };

  if (loading || !profile) return <LoadingState label="Analyzing extracted resume..." />;

  const primaryResume = profile.resumes.find((r) => r.is_primary) || profile.resumes[0];
  const detectedSections = Object.keys(primaryResume?.sections_json || {});

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Resume Analysis</h1>
        <p className="text-sm text-slate-500">
          Review detected sections, extracted entities, and correct your skills anytime.
        </p>
      </div>

      {profile.uncertain_fields_json.length > 0 && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 flex items-start gap-3 text-sm text-amber-900">
          <AlertTriangle className="h-5 w-5 text-amber-600 shrink-0 mt-0.5" />
          <div>
            <b>Incomplete or uncertain fields:</b> {profile.uncertain_fields_json.join(", ")}.
            Please verify or update them in Profile Settings.
          </div>
        </div>
      )}

      <div className="grid md:grid-cols-2 gap-6">
        <Card className="space-y-3">
          <h2 className="font-semibold text-slate-900">Detected Resume Sections</h2>
          {detectedSections.length === 0 ? (
            <p className="text-sm text-slate-500">Upload a resume to detect sections.</p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {detectedSections.map((sec) => (
                <Badge key={sec} variant="success" className="capitalize">
                  <CheckCircle2 className="h-3 w-3 mr-1" /> {sec.replace("_", " ")}
                </Badge>
              ))}
            </div>
          )}

          {primaryResume?.regex_entities_json && (
            <div className="pt-3 border-t border-slate-100 text-xs space-y-1.5 text-slate-600">
              <div><b>Emails:</b> {(primaryResume.regex_entities_json.emails || []).join(", ") || "None"}</div>
              <div><b>Phones:</b> {(primaryResume.regex_entities_json.phones || []).join(", ") || "None"}</div>
              <div><b>LinkedIn:</b> {primaryResume.regex_entities_json.linkedin_url || "None"}</div>
              <div><b>GitHub:</b> {primaryResume.regex_entities_json.github_url || "None"}</div>
              <div>
                <b>Experience Evidence:</b>{" "}
                {primaryResume.regex_entities_json.experience_evidence || "Not stated"}
              </div>
            </div>
          )}
        </Card>

        <Card className="space-y-4">
          <h2 className="font-semibold text-slate-900">Extracted &amp; Editable Skills</h2>
          <div className="flex flex-wrap gap-1.5">
            {profile.skills.map((s) => (
              <Badge key={s.id} variant={s.is_verified ? "success" : "info"}>
                {s.canonical_name} ({s.category})
              </Badge>
            ))}
          </div>
          <div className="space-y-2 pt-2">
            <label className="block text-xs font-medium text-slate-600">
              Correct or add skills (comma-separated)
            </label>
            <div className="flex gap-2">
              <Input value={skillsInput} onChange={(e) => setSkillsInput(e.target.value)} />
              <Button onClick={saveSkills} loading={saving}>
                <Save className="h-4 w-4" /> Save
              </Button>
            </div>
          </div>
        </Card>
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        <Card>
          <h2 className="font-semibold text-slate-900 mb-3">Work Experience ({profile.work_experience.length})</h2>
          {profile.work_experience.length === 0 ? (
            <p className="text-sm text-slate-500">No work experience entries extracted.</p>
          ) : (
            <div className="space-y-3">
              {profile.work_experience.map((w) => (
                <div key={w.id} className="border-l-2 border-brand-200 pl-3 text-sm">
                  <div className="font-semibold">{w.job_title}</div>
                  <div className="text-xs text-slate-500">
                    {w.company_name} • {w.start_date || "?"} – {w.end_date || "?"}
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card>
          <h2 className="font-semibold text-slate-900 mb-3">Education ({profile.education.length})</h2>
          {profile.education.length === 0 ? (
            <p className="text-sm text-slate-500">No education entries extracted.</p>
          ) : (
            <div className="space-y-2 text-sm">
              {profile.education.map((e) => (
                <div key={e.id}>
                  <b>{e.degree || "Degree"}</b> {e.field_of_study || ""} — {e.institution} ({e.end_year || "?"})
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
