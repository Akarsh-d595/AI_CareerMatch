import React, { useEffect, useState } from "react";
import { ClipboardCheck, ExternalLink, Plus, Trash2 } from "lucide-react";
import { api, extractApiError } from "../../lib/api";
import type { JobApplication } from "../../types";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  LoadingState,
  Select,
  Textarea,
  useToast,
} from "../../components/ui";

const APP_STATUSES = ["Saved", "Interested", "Applied", "Interview", "Offer", "Rejected", "Withdrawn"];

export function ApplicationsPage() {
  const { toast } = useToast();
  const [apps, setApps] = useState<JobApplication[]>([]);
  const [stats, setStats] = useState<{ total: number; by_status: Record<string, number> }>({
    total: 0,
    by_status: {},
  });
  const [loading, setLoading] = useState(true);
  const [showAdd, setShowAdd] = useState(false);
  const [jobTitle, setJobTitle] = useState("");
  const [company, setCompany] = useState("");
  const [url, setUrl] = useState("");
  const [status, setStatus] = useState("Applied");
  const [notes, setNotes] = useState("");

  const load = async () => {
    setLoading(true);
    try {
      const [aRes, sRes] = await Promise.all([
        api.get<JobApplication[]>("/applications"),
        api.get("/applications/stats"),
      ]);
      setApps(aRes.data);
      setStats(sRes.data);
    } catch (err) {
      toast(extractApiError(err), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const addManual = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/applications", {
        job_title: jobTitle,
        company,
        application_url: url || null,
        status,
        notes: notes || null,
      });
      toast("Application added to tracker", "success");
      setShowAdd(false);
      setJobTitle("");
      setCompany("");
      setUrl("");
      setNotes("");
      load();
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  const updateStatus = async (id: number, newStatus: string) => {
    try {
      await api.patch(`/applications/${id}`, { status: newStatus });
      toast(`Status updated to ${newStatus}`, "success");
      load();
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  const deleteApp = async (id: number) => {
    try {
      await api.delete(`/applications/${id}`);
      toast("Application removed", "info");
      load();
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Application Tracker</h1>
          <p className="text-sm text-slate-500">
            Track your applications manually from Saved and Interested through Offer.
          </p>
        </div>
        <Button onClick={() => setShowAdd((v) => !v)}>
          <Plus className="h-4 w-4" /> {showAdd ? "Cancel" : "Log Application"}
        </Button>
      </div>

      <div className="grid grid-cols-3 sm:grid-cols-7 gap-2.5">
        {APP_STATUSES.map((st) => (
          <Card key={st} className="p-3 text-center">
            <div className="text-lg font-bold text-slate-900">{stats.by_status[st] || 0}</div>
            <div className="text-[11px] text-slate-500">{st}</div>
          </Card>
        ))}
      </div>

      {showAdd && (
        <Card>
          <form onSubmit={addManual} className="space-y-3">
            <div className="grid md:grid-cols-3 gap-3">
              <Input
                required
                placeholder="Job Title"
                value={jobTitle}
                onChange={(e) => setJobTitle(e.target.value)}
              />
              <Input
                required
                placeholder="Company"
                value={company}
                onChange={(e) => setCompany(e.target.value)}
              />
              <Select value={status} onChange={(e) => setStatus(e.target.value)}>
                {APP_STATUSES.map((st) => (
                  <option key={st} value={st}>{st}</option>
                ))}
              </Select>
            </div>
            <Input
              placeholder="Application URL (optional)"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
            />
            <Textarea
              rows={2}
              placeholder="Notes..."
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
            />
            <Button type="submit">Save Application</Button>
          </form>
        </Card>
      )}

      {loading ? (
        <LoadingState label="Loading applications..." />
      ) : apps.length === 0 ? (
        <EmptyState
          icon={<ClipboardCheck className="h-7 w-7" />}
          title="No applications tracked yet"
          description="Mark recommended jobs as Applied or log an application manually above."
        />
      ) : (
        <div className="space-y-4">
          {apps.map((app) => (
            <Card key={app.id} className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="font-bold text-slate-900">{app.job_title}</h3>
                    <Badge variant="info">{app.status}</Badge>
                  </div>
                  <div className="text-xs text-slate-500">
                    {app.company} • Updated {new Date(app.updated_at).toLocaleDateString()}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Select
                    value={app.status}
                    onChange={(e) => updateStatus(app.id, e.target.value)}
                    className="w-36 py-1 text-xs"
                  >
                    {APP_STATUSES.map((st) => (
                      <option key={st} value={st}>{st}</option>
                    ))}
                  </Select>
                  {app.application_url && (
                    <a href={app.application_url} target="_blank" rel="noreferrer">
                      <Button size="sm" variant="outline">
                        <ExternalLink className="h-3.5 w-3.5" />
                      </Button>
                    </a>
                  )}
                  <Button size="sm" variant="ghost" onClick={() => deleteApp(app.id)}>
                    <Trash2 className="h-4 w-4 text-rose-600" />
                  </Button>
                </div>
              </div>
              {app.notes && <p className="text-xs text-slate-600">{app.notes}</p>}
              {app.timeline_json.length > 0 && (
                <div className="pt-2 border-t border-slate-100 flex flex-wrap gap-3 text-[11px] text-slate-500">
                  {app.timeline_json.map((ev, idx) => (
                    <span key={idx} className="bg-slate-50 rounded-lg px-2 py-1">
                      <b>{ev.status}</b> ({new Date(ev.timestamp).toLocaleDateString()}): {ev.note}
                    </span>
                  ))}
                </div>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
