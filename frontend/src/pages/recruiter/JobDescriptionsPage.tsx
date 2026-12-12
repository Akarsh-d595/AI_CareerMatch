import React, { useEffect, useState } from "react";
import { Briefcase, Plus, Trash2 } from "lucide-react";
import { api, extractApiError } from "../../lib/api";
import type { JobDescription } from "../../types";
import {
  Badge,
  Button,
  Card,
  ConfirmDialog,
  EmptyState,
  Input,
  LoadingState,
  Select,
  Textarea,
  useToast,
} from "../../components/ui";

export function JobDescriptionsPage() {
  const { toast } = useToast();
  const [jobs, setJobs] = useState<JobDescription[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [deleteId, setDeleteId] = useState<number | null>(null);

  const [title, setTitle] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [description, setDescription] = useState("");
  const [reqSkills, setReqSkills] = useState("");
  const [prefSkills, setPrefSkills] = useState("");
  const [minExp, setMinExp] = useState("2");
  const [eduReq, setEduReq] = useState("Bachelor's in Computer Science");
  const [location, setLocation] = useState("Remote");
  const [workMode, setWorkMode] = useState<"remote" | "hybrid" | "onsite">("hybrid");
  const [salaryMin, setSalaryMin] = useState("");
  const [salaryMax, setSalaryMax] = useState("");
  const [wReq, setWReq] = useState(40);
  const [wPref, setWPref] = useState(20);
  const [wSem, setWSem] = useState(15);
  const [wExp, setWExp] = useState(15);
  const [wEdu, setWEdu] = useState(10);

  const loadJobs = async () => {
    setLoading(true);
    try {
      const resp = await api.get<JobDescription[]>("/jobs");
      setJobs(resp.data);
    } catch (err) {
      toast(extractApiError(err), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadJobs();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/jobs", {
        title,
        company_name: companyName,
        description,
        required_skills: reqSkills.split(",").map((s) => s.trim()).filter(Boolean),
        preferred_skills: prefSkills.split(",").map((s) => s.trim()).filter(Boolean),
        min_experience_years: Number(minExp) || 0,
        education_requirement: eduReq || null,
        location: location || null,
        work_mode: workMode,
        salary_min: salaryMin ? Number(salaryMin) : null,
        salary_max: salaryMax ? Number(salaryMax) : null,
        weights: {
          required_skills: wReq,
          preferred_skills: wPref,
          semantic_similarity: wSem,
          experience: wExp,
          education: wEdu,
        },
      });
      toast("Job description created", "success");
      setShowForm(false);
      setTitle("");
      setDescription("");
      setReqSkills("");
      setPrefSkills("");
      loadJobs();
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  const confirmDelete = async () => {
    if (!deleteId) return;
    try {
      await api.delete(`/jobs/${deleteId}`);
      toast("Job description deleted", "success");
      setDeleteId(null);
      loadJobs();
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Job Descriptions</h1>
          <p className="text-sm text-slate-500">Define roles, skill requirements, and scoring weights.</p>
        </div>
        <Button onClick={() => setShowForm((v) => !v)}>
          <Plus className="h-4 w-4" /> {showForm ? "Cancel" : "New Job Description"}
        </Button>
      </div>

      {showForm && (
        <Card>
          <form onSubmit={handleCreate} className="space-y-4">
            <div className="grid md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Job Title</label>
                <Input required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Senior Python Engineer" />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Company / Team</label>
                <Input value={companyName} onChange={(e) => setCompanyName(e.target.value)} placeholder="Acme Corp" />
              </div>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Description</label>
              <Textarea required rows={4} value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Role responsibilities and tech stack..." />
            </div>
            <div className="grid md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Required Skills (comma-separated)</label>
                <Input value={reqSkills} onChange={(e) => setReqSkills(e.target.value)} placeholder="Python, FastAPI, PostgreSQL" />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Preferred Skills (comma-separated)</label>
                <Input value={prefSkills} onChange={(e) => setPrefSkills(e.target.value)} placeholder="Docker, React, NLP" />
              </div>
            </div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Min Exp (yrs)</label>
                <Input type="number" step="0.5" min="0" value={minExp} onChange={(e) => setMinExp(e.target.value)} />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Work Mode</label>
                <Select value={workMode} onChange={(e) => setWorkMode(e.target.value as any)}>
                  <option value="remote">Remote</option>
                  <option value="hybrid">Hybrid</option>
                  <option value="onsite">On-site</option>
                </Select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Location</label>
                <Input value={location} onChange={(e) => setLocation(e.target.value)} />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Education</label>
                <Input value={eduReq} onChange={(e) => setEduReq(e.target.value)} />
              </div>
            </div>
            <div className="grid grid-cols-2 md:grid-cols-7 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Salary Min</label>
                <Input type="number" value={salaryMin} onChange={(e) => setSalaryMin(e.target.value)} placeholder="120000" />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Salary Max</label>
                <Input type="number" value={salaryMax} onChange={(e) => setSalaryMax(e.target.value)} placeholder="160000" />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Req %</label>
                <Input type="number" value={wReq} onChange={(e) => setWReq(Number(e.target.value))} />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Pref %</label>
                <Input type="number" value={wPref} onChange={(e) => setWPref(Number(e.target.value))} />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Sem %</label>
                <Input type="number" value={wSem} onChange={(e) => setWSem(Number(e.target.value))} />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Exp %</label>
                <Input type="number" value={wExp} onChange={(e) => setWExp(Number(e.target.value))} />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Edu %</label>
                <Input type="number" value={wEdu} onChange={(e) => setWEdu(Number(e.target.value))} />
              </div>
            </div>
            <Button type="submit">Save Job Description</Button>
          </form>
        </Card>
      )}

      {loading ? (
        <LoadingState label="Loading job descriptions..." />
      ) : jobs.length === 0 ? (
        <EmptyState
          icon={<Briefcase className="h-7 w-7" />}
          title="No job descriptions yet"
          description="Create your first job description to start ranking candidates."
        />
      ) : (
        <div className="grid md:grid-cols-2 gap-5">
          {jobs.map((jd) => (
            <Card key={jd.id} className="space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h3 className="font-semibold text-lg text-slate-900">{jd.title}</h3>
                  <p className="text-xs text-slate-500">
                    {jd.company_name || "Internal Role"} • {jd.location || "Location flexible"} ({jd.work_mode})
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant="success">{jd.status}</Badge>
                  <button
                    onClick={() => setDeleteId(jd.id)}
                    className="text-slate-400 hover:text-rose-600 p-1"
                    title="Delete JD"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
              <p className="text-sm text-slate-600 line-clamp-3">{jd.description}</p>
              <div className="flex flex-wrap gap-1.5">
                {jd.required_skills_json.map((s) => (
                  <Badge key={s} variant="info">{s}</Badge>
                ))}
                {jd.preferred_skills_json.map((s) => (
                  <Badge key={s} variant="outline">{s}</Badge>
                ))}
              </div>
              <div className="text-xs text-slate-500 pt-1">
                Min Experience: {jd.min_experience_years} yrs •{" "}
                {jd.salary_min && jd.salary_max
                  ? `${jd.salary_currency} ${jd.salary_min.toLocaleString()}–${jd.salary_max.toLocaleString()}`
                  : "Salary not specified"}
              </div>
            </Card>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={deleteId !== null}
        title="Delete Job Description?"
        description="This will remove the job description and its associated match records."
        confirmLabel="Delete"
        danger
        onConfirm={confirmDelete}
        onCancel={() => setDeleteId(null)}
      />
    </div>
  );
}
