import React, { useEffect, useState } from "react";
import { BellRing, Bookmark, ExternalLink, Trash2 } from "lucide-react";
import { api, extractApiError } from "../../lib/api";
import type { JobListing } from "../../types";
import { Badge, Button, Card, EmptyState, Input, LoadingState, useToast } from "../../components/ui";

interface SavedJobRow {
  saved_id: number;
  notes?: string | null;
  reminder_at?: string | null;
  reminder_sent: boolean;
  created_at: string;
  job: JobListing;
}

export function SavedJobsPage() {
  const { toast } = useToast();
  const [items, setItems] = useState<SavedJobRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [reminderMap, setReminderMap] = useState<Record<number, string>>({});

  const load = async () => {
    setLoading(true);
    try {
      const resp = await api.get<SavedJobRow[]>("/jobs/saved");
      setItems(resp.data);
    } catch (err) {
      toast(extractApiError(err), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const setReminder = async (jobId: number) => {
    const dt = reminderMap[jobId];
    if (!dt) return;
    try {
      await api.post(`/jobs/${jobId}/save`, { reminder_at: new Date(dt).toISOString() });
      toast("Application reminder scheduled", "success");
      load();
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  const removeSaved = async (jobId: number) => {
    try {
      await api.delete(`/jobs/${jobId}/save`);
      toast("Removed from saved jobs", "info");
      load();
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  const markApplied = async (job: JobListing) => {
    try {
      await api.post("/applications", { job_listing_id: job.id, status: "Applied" });
      toast("Moved to Application Tracker as Applied", "success");
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  if (loading) return <LoadingState label="Loading saved jobs..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Saved Jobs</h1>
        <p className="text-sm text-slate-500">
          Review bookmarked roles, schedule application reminders, and track your submissions.
        </p>
      </div>

      {items.length === 0 ? (
        <EmptyState
          icon={<Bookmark className="h-7 w-7" />}
          title="No saved jobs yet"
          description="Bookmark jobs from Recommended Jobs to review them later or set deadline reminders."
        />
      ) : (
        <div className="space-y-4">
          {items.map((row) => (
            <Card key={row.saved_id} className="space-y-3">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="font-bold text-slate-900">{row.job.title}</h3>
                    {row.job.is_sample && <Badge variant="warning">Sample</Badge>}
                  </div>
                  <p className="text-xs text-slate-500">
                    {row.job.company} • {row.job.location} ({row.job.work_mode})
                  </p>
                </div>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" onClick={() => markApplied(row.job)}>
                    Mark Applied
                  </Button>
                  <a href={row.job.application_url} target="_blank" rel="noreferrer">
                    <Button size="sm">
                      Apply <ExternalLink className="h-3.5 w-3.5" />
                    </Button>
                  </a>
                  <Button size="sm" variant="ghost" onClick={() => removeSaved(row.job.id)}>
                    <Trash2 className="h-4 w-4 text-rose-600" />
                  </Button>
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-3 pt-2 border-t border-slate-100 text-xs">
                <BellRing className="h-4 w-4 text-brand-600" />
                <span className="text-slate-600">
                  {row.reminder_at
                    ? `Reminder set for ${new Date(row.reminder_at).toLocaleString()}`
                    : "Set application reminder:"}
                </span>
                <Input
                  type="datetime-local"
                  value={reminderMap[row.job.id] || ""}
                  onChange={(e) =>
                    setReminderMap((prev) => ({ ...prev, [row.job.id]: e.target.value }))
                  }
                  className="w-56 py-1 text-xs"
                />
                <Button size="sm" variant="outline" onClick={() => setReminder(row.job.id)}>
                  Save Reminder
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
