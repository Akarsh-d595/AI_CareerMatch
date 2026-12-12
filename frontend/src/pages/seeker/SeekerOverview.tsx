import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Bell, Bookmark, ClipboardCheck, FileText, Sparkles } from "lucide-react";
import { api, extractApiError } from "../../lib/api";
import type { CandidateDetail, JobRecommendation, NotificationItem } from "../../types";
import { Badge, Button, Card, LoadingState, useToast } from "../../components/ui";

export function SeekerOverview() {
  const { toast } = useToast();
  const [profile, setProfile] = useState<CandidateDetail | null>(null);
  const [recs, setRecs] = useState<JobRecommendation[]>([]);
  const [appStats, setAppStats] = useState<{ total: number; by_status: Record<string, number> }>({
    total: 0,
    by_status: {},
  });
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get<CandidateDetail>("/candidates/me/profile"),
      api.get<JobRecommendation[]>("/jobs/recommended?limit=5"),
      api.get("/applications/stats"),
      api.get<NotificationItem[]>("/notifications?unread_only=true"),
    ])
      .then(([p, r, a, n]) => {
        setProfile(p.data);
        setRecs(r.data);
        setAppStats(a.data);
        setUnreadCount(n.data.length);
      })
      .catch((err) => toast(extractApiError(err), "error"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState label="Loading your career dashboard..." />;

  const chartData = Object.entries(appStats.by_status || {}).map(([status, count]) => ({
    status,
    count,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Welcome, {profile?.full_name || "Candidate"}
          </h1>
          <p className="text-sm text-slate-500">
            Your resume insights, personalized job recommendations, and application pipeline.
          </p>
        </div>
        <div className="flex gap-2">
          <Link to="/seeker/resume">
            <Button>Upload / Replace Resume</Button>
          </Link>
          <Link to="/seeker/recommended">
            <Button variant="outline">Browse Matches</Button>
          </Link>
        </div>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="p-4">
          <FileText className="h-5 w-5 text-brand-600 mb-2" />
          <div className="text-2xl font-bold">{profile?.skills.length ?? 0}</div>
          <div className="text-xs text-slate-500">Extracted Skills</div>
        </Card>
        <Card className="p-4">
          <Sparkles className="h-5 w-5 text-emerald-600 mb-2" />
          <div className="text-2xl font-bold">
            {recs.filter((r) => r.overall_score >= 60).length}
          </div>
          <div className="text-xs text-slate-500">Strong Job Matches</div>
        </Card>
        <Card className="p-4">
          <ClipboardCheck className="h-5 w-5 text-indigo-600 mb-2" />
          <div className="text-2xl font-bold">{appStats.total}</div>
          <div className="text-xs text-slate-500">Tracked Applications</div>
        </Card>
        <Card className="p-4">
          <Bell className="h-5 w-5 text-amber-600 mb-2" />
          <div className="text-2xl font-bold">{unreadCount}</div>
          <div className="text-xs text-slate-500">Unread Job Alerts</div>
        </Card>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <Card>
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-slate-900">Top Recommended Jobs</h2>
            <Link to="/seeker/recommended" className="text-xs text-brand-600 hover:underline">
              View all
            </Link>
          </div>
          {recs.length === 0 ? (
            <p className="text-sm text-slate-500">
              Upload your resume to unlock personalized job recommendations.
            </p>
          ) : (
            <div className="space-y-3">
              {recs.slice(0, 4).map((r) => (
                <div
                  key={r.job.id}
                  className="rounded-xl border border-slate-100 p-3 flex items-center justify-between gap-3"
                >
                  <div className="min-w-0">
                    <div className="font-semibold text-sm text-slate-900 truncate">{r.job.title}</div>
                    <div className="text-xs text-slate-500 truncate">
                      {r.job.company} • {r.job.location}
                    </div>
                  </div>
                  <Badge variant={r.overall_score >= 75 ? "success" : "info"}>
                    {r.overall_score.toFixed(0)}% Match
                  </Badge>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card>
          <h2 className="font-semibold text-slate-900 mb-4">Application Pipeline</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="status" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#4f46e5" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
    </div>
  );
}
