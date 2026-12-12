import React, { useEffect, useState } from "react";
import { Bell, CheckCheck, ExternalLink } from "lucide-react";
import { api, extractApiError } from "../../lib/api";
import type { NotificationItem, NotificationPreference } from "../../types";
import {
  Badge,
  Button,
  Card,
  EmptyState,
  Input,
  LoadingState,
  Select,
  useToast,
} from "../../components/ui";

export function NotificationsPage() {
  const { toast } = useToast();
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [prefs, setPrefs] = useState<NotificationPreference | null>(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const [nRes, pRes] = await Promise.all([
        api.get<NotificationItem[]>("/notifications"),
        api.get<NotificationPreference>("/notifications/preferences"),
      ]);
      setNotifications(nRes.data);
      setPrefs(pRes.data);
    } catch (err) {
      toast(extractApiError(err), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const savePrefs = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!prefs) return;
    try {
      const resp = await api.patch<NotificationPreference>("/notifications/preferences", {
        alerts_enabled: prefs.alerts_enabled,
        email_enabled: prefs.email_enabled,
        frequency: prefs.frequency,
        min_match_score: prefs.min_match_score,
        reminders_enabled: prefs.reminders_enabled,
      });
      setPrefs(resp.data);
      toast("Notification preferences saved", "success");
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  const markRead = async (id: number) => {
    try {
      await api.patch(`/notifications/${id}/read`);
      setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  const markAllRead = async () => {
    try {
      await api.post("/notifications/read-all");
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
      toast("All notifications marked read", "success");
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  if (loading) return <LoadingState label="Loading notifications..." />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Notifications &amp; Job Alerts</h1>
          <p className="text-sm text-slate-500">Manage alert thresholds, digest frequency, and notification history.</p>
        </div>
        {notifications.some((n) => !n.is_read) && (
          <Button variant="outline" size="sm" onClick={markAllRead}>
            <CheckCheck className="h-4 w-4" /> Mark All Read
          </Button>
        )}
      </div>

      {prefs && (
        <Card>
          <h2 className="font-semibold text-slate-900 mb-4">Alert Preferences</h2>
          <form onSubmit={savePrefs} className="grid md:grid-cols-5 gap-4 items-end">
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={prefs.alerts_enabled}
                onChange={(e) => setPrefs({ ...prefs, alerts_enabled: e.target.checked })}
              />
              Enable Job Alerts
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={prefs.email_enabled}
                onChange={(e) => setPrefs({ ...prefs, email_enabled: e.target.checked })}
              />
              Email Digests
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={prefs.reminders_enabled}
                onChange={(e) => setPrefs({ ...prefs, reminders_enabled: e.target.checked })}
              />
              Saved Reminders
            </label>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Frequency</label>
              <Select
                value={prefs.frequency}
                onChange={(e) => setPrefs({ ...prefs, frequency: e.target.value as any })}
              >
                <option value="daily">Daily</option>
                <option value="weekly">Weekly</option>
              </Select>
            </div>
            <div className="flex gap-2 items-end">
              <div className="flex-1">
                <label className="block text-xs font-medium text-slate-600 mb-1">Min Score (%)</label>
                <Input
                  type="number"
                  min="0"
                  max="100"
                  value={prefs.min_match_score}
                  onChange={(e) => setPrefs({ ...prefs, min_match_score: Number(e.target.value) })}
                />
              </div>
              <Button type="submit">Save</Button>
            </div>
          </form>
        </Card>
      )}

      {notifications.length === 0 ? (
        <EmptyState
          icon={<Bell className="h-7 w-7" />}
          title="No notifications yet"
          description="You will receive alerts here whenever new jobs exceed your compatibility threshold."
        />
      ) : (
        <div className="space-y-3">
          {notifications.map((n) => (
            <Card
              key={n.id}
              className={n.is_read ? "opacity-75" : "border-brand-200 bg-brand-50/20"}
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-sm text-slate-900">{n.title}</span>
                    {!n.is_read && <Badge variant="info">New</Badge>}
                  </div>
                  <p className="text-xs text-slate-600 mt-1">{n.message}</p>
                  <div className="text-[11px] text-slate-400 mt-1">
                    {new Date(n.created_at).toLocaleString()}
                  </div>
                </div>
                <div className="flex gap-2">
                  {n.application_url && (
                    <a href={n.application_url} target="_blank" rel="noreferrer">
                      <Button size="sm" variant="outline">
                        Apply <ExternalLink className="h-3.5 w-3.5" />
                      </Button>
                    </a>
                  )}
                  {!n.is_read && (
                    <Button size="sm" variant="ghost" onClick={() => markRead(n.id)}>
                      Mark Read
                    </Button>
                  )}
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
