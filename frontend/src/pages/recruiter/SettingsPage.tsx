import React, { useEffect, useState } from "react";
import { Play, Plus, RefreshCw, Trash2 } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { api, extractApiError } from "../../lib/api";
import type { AutomationRun, JobSourceItem, SkillDictionaryItem } from "../../types";
import { Badge, Button, Card, Input, LoadingState, Select, useToast } from "../../components/ui";

const CATEGORIES = [
  "Programming Languages",
  "Frontend Development",
  "Backend Development",
  "Databases",
  "Cloud Computing",
  "DevOps",
  "Artificial Intelligence",
  "Machine Learning",
  "Data Science",
  "Cybersecurity",
  "Testing",
  "Tools and Frameworks",
  "Soft Skills",
];

export function SettingsPage() {
  const { user } = useAuth();
  const { toast } = useToast();
  const [skills, setSkills] = useState<SkillDictionaryItem[]>([]);
  const [sources, setSources] = useState<JobSourceItem[]>([]);
  const [runs, setRuns] = useState<AutomationRun[]>([]);
  const [autoStatus, setAutoStatus] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  const [newName, setNewName] = useState("");
  const [newCategory, setNewCategory] = useState(CATEGORIES[0]);
  const [newSynonyms, setNewSynonyms] = useState("");
  const [searchSkill, setSearchSkill] = useState("");

  const loadAll = async () => {
    setLoading(true);
    try {
      const [skRes, srcRes, stRes, histRes] = await Promise.all([
        api.get<SkillDictionaryItem[]>("/skills"),
        api.get<JobSourceItem[]>("/automation/sources"),
        api.get("/automation/status"),
        api.get<AutomationRun[]>("/automation/history"),
      ]);
      setSkills(skRes.data);
      setSources(srcRes.data);
      setAutoStatus(stRes.data);
      setRuns(histRes.data);
    } catch (err) {
      toast(extractApiError(err), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const addSkill = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/skills", {
        canonical_name: newName,
        category: newCategory,
        synonyms: newSynonyms.split(",").map((s) => s.trim()).filter(Boolean),
      });
      toast(`Added skill "${newName}"`, "success");
      setNewName("");
      setNewSynonyms("");
      loadAll();
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  const removeSkill = async (id: number) => {
    try {
      await api.delete(`/skills/${id}`);
      toast("Skill removed", "success");
      loadAll();
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  const toggleSource = async (src: JobSourceItem) => {
    try {
      await api.patch(`/automation/sources/${src.id}`, { is_enabled: !src.is_enabled });
      toast(`Updated ${src.name}`, "success");
      loadAll();
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  const triggerSync = async (endpoint: string) => {
    try {
      const resp = await api.post(`${endpoint}?sync=true`);
      toast(resp.data.message, "success");
      loadAll();
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  if (loading) return <LoadingState label="Loading settings & automation..." />;

  const filteredSkills = skills.filter(
    (s) =>
      !searchSkill ||
      s.canonical_name.toLowerCase().includes(searchSkill.toLowerCase()) ||
      s.synonyms_json.some((syn) => syn.toLowerCase().includes(searchSkill.toLowerCase()))
  );

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Settings &amp; Administration</h1>
        <p className="text-sm text-slate-500">
          Manage the dynamic Skill Dictionary, job discovery providers, and background automation.
        </p>
      </div>

      {/* Automation & Job Sources */}
      <Card className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Automation &amp; Job Discovery Providers</h2>
            <p className="text-xs text-slate-500">
              Scheduler active: {autoStatus?.scheduler_running ? "Yes" : "No"} • Credentials configured via environment variables
            </p>
          </div>
          <div className="flex gap-2">
            <Button size="sm" variant="outline" onClick={() => triggerSync("/automation/trigger-discovery")}>
              <RefreshCw className="h-4 w-4" /> Run Job Discovery
            </Button>
            <Button size="sm" onClick={() => triggerSync("/automation/trigger-alerts")}>
              <Play className="h-4 w-4" /> Dispatch Alerts
            </Button>
          </div>
        </div>

        <div className="grid md:grid-cols-2 gap-3">
          {sources.map((src) => (
            <div key={src.id} className="rounded-xl border border-slate-200 p-4 flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-semibold text-sm text-slate-900">{src.name}</span>
                  {src.is_demo && <Badge variant="warning">Sample Demo</Badge>}
                </div>
                <div className="text-xs text-slate-500 mt-0.5">
                  Provider: {src.provider_type} • {src.last_status || "Idle"}
                </div>
              </div>
              {user?.role === "admin" ? (
                <Button
                  size="sm"
                  variant={src.is_enabled ? "primary" : "outline"}
                  onClick={() => toggleSource(src)}
                >
                  {src.is_enabled ? "Enabled" : "Disabled"}
                </Button>
              ) : (
                <Badge variant={src.is_enabled ? "success" : "default"}>
                  {src.is_enabled ? "Enabled" : "Disabled"}
                </Badge>
              )}
            </div>
          ))}
        </div>

        {runs.length > 0 && (
          <div>
            <h3 className="text-xs font-semibold uppercase text-slate-500 mb-2">Recent Automation Runs</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 text-slate-500">
                  <tr>
                    <th className="px-3 py-2">Job</th>
                    <th className="px-3 py-2">Status</th>
                    <th className="px-3 py-2">Processed / Created</th>
                    <th className="px-3 py-2">Started</th>
                    <th className="px-3 py-2">Error</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {runs.slice(0, 8).map((r) => (
                    <tr key={r.id}>
                      <td className="px-3 py-2 font-medium">{r.job_name}</td>
                      <td className="px-3 py-2">
                        <Badge variant={r.status === "success" ? "success" : "warning"}>{r.status}</Badge>
                      </td>
                      <td className="px-3 py-2">{r.items_processed} / {r.items_created}</td>
                      <td className="px-3 py-2">{new Date(r.started_at).toLocaleString()}</td>
                      <td className="px-3 py-2 text-rose-600">{r.error_message || "-"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </Card>

      {/* Dynamic Skill Dictionary */}
      <Card className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Dynamic Skill Dictionary ({skills.length})</h2>
            <p className="text-xs text-slate-500">Add or remove canonical skills and synonyms without changing code.</p>
          </div>
          <Input
            placeholder="Filter skills..."
            value={searchSkill}
            onChange={(e) => setSearchSkill(e.target.value)}
            className="w-64"
          />
        </div>

        <form onSubmit={addSkill} className="grid md:grid-cols-4 gap-3 bg-slate-50 p-4 rounded-xl">
          <Input
            required
            placeholder="Canonical skill (e.g. FastAPI)"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
          />
          <Select value={newCategory} onChange={(e) => setNewCategory(e.target.value)}>
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </Select>
          <Input
            placeholder="Synonyms (comma-separated)"
            value={newSynonyms}
            onChange={(e) => setNewSynonyms(e.target.value)}
          />
          <Button type="submit">
            <Plus className="h-4 w-4" /> Add Skill
          </Button>
        </form>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3 max-h-96 overflow-y-auto pr-1">
          {filteredSkills.map((sk) => (
            <div key={sk.id} className="rounded-xl border border-slate-200 p-3 flex items-start justify-between gap-2">
              <div className="min-w-0">
                <div className="font-semibold text-sm text-slate-900">{sk.canonical_name}</div>
                <div className="text-[11px] text-brand-600">{sk.category}</div>
                {sk.synonyms_json.length > 0 && (
                  <div className="text-[11px] text-slate-500 mt-1 truncate">
                    Synonyms: {sk.synonyms_json.join(", ")}
                  </div>
                )}
              </div>
              <button
                onClick={() => removeSkill(sk.id)}
                className="text-slate-400 hover:text-rose-600 shrink-0"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
