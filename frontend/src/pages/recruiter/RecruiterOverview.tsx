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
import { CheckCircle2, Clock, FileText, TrendingUp, Users, XCircle } from "lucide-react";
import { api, extractApiError } from "../../lib/api";
import { Badge, Button, Card, LoadingState, useToast } from "../../components/ui";

interface DashboardStats {
  total_candidates: number;
  total_resumes: number;
  shortlisted_candidates: number;
  rejected_candidates: number;
  pending_reviews: number;
  average_compatibility_score: number;
  stage_breakdown: Record<string, number>;
  recent_activity: Array<{
    id: number;
    full_name: string;
    headline?: string | null;
    hiring_stage: string;
    updated_at: string;
  }>;
}

export function RecruiterOverview() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const { toast } = useToast();

  useEffect(() => {
    api
      .get<DashboardStats>("/candidates/dashboard/stats")
      .then((res) => setStats(res.data))
      .catch((err) => toast(extractApiError(err), "error"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState label="Loading recruiter overview..." />;

  const chartData = Object.entries(stats?.stage_breakdown || {}).map(([stage, count]) => ({
    stage: stage.charAt(0).toUpperCase() + stage.slice(1),
    count,
  }));

  const kpis = [
    { label: "Total Candidates", value: stats?.total_candidates ?? 0, icon: <Users className="h-5 w-5 text-brand-600" /> },
    { label: "Uploaded Resumes", value: stats?.total_resumes ?? 0, icon: <FileText className="h-5 w-5 text-indigo-600" /> },
    { label: "Shortlisted", value: stats?.shortlisted_candidates ?? 0, icon: <CheckCircle2 className="h-5 w-5 text-emerald-600" /> },
    { label: "Pending Reviews", value: stats?.pending_reviews ?? 0, icon: <Clock className="h-5 w-5 text-amber-600" /> },
    { label: "Rejected", value: stats?.rejected_candidates ?? 0, icon: <XCircle className="h-5 w-5 text-rose-600" /> },
    { label: "Avg Match Score", value: `${stats?.average_compatibility_score ?? 0}%`, icon: <TrendingUp className="h-5 w-5 text-brand-600" /> },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Recruiter Overview</h1>
          <p className="text-sm text-slate-500">Hiring funnel metrics and recent resume screening activity.</p>
        </div>
        <div className="flex gap-2">
          <Link to="/recruiter/upload">
            <Button>Upload Resumes</Button>
          </Link>
          <Link to="/recruiter/matching">
            <Button variant="outline">Run Matching</Button>
          </Link>
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        {kpis.map((k) => (
          <Card key={k.label} className="p-4">
            <div className="flex items-center justify-between mb-2">
              {k.icon}
            </div>
            <div className="text-2xl font-bold text-slate-900">{k.value}</div>
            <div className="text-xs text-slate-500 mt-0.5">{k.label}</div>
          </Card>
        ))}
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2">
          <h2 className="text-base font-semibold text-slate-900 mb-4">Candidates by Hiring Stage</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="stage" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#4f46e5" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <h2 className="text-base font-semibold text-slate-900 mb-4">Recent Candidate Activity</h2>
          {stats?.recent_activity.length ? (
            <div className="space-y-3">
              {stats.recent_activity.map((item) => (
                <Link
                  key={item.id}
                  to={`/recruiter/candidates/${item.id}`}
                  className="flex items-center justify-between rounded-xl border border-slate-100 p-3 hover:bg-slate-50 transition-colors"
                >
                  <div className="min-w-0">
                    <div className="font-medium text-sm text-slate-900 truncate">{item.full_name}</div>
                    <div className="text-xs text-slate-500 truncate">{item.headline || "No headline extracted"}</div>
                  </div>
                  <Badge variant="info" className="capitalize shrink-0 ml-2">
                    {item.hiring_stage}
                  </Badge>
                </Link>
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500">
              No candidates uploaded yet. Upload resumes to begin screening.
            </p>
          )}
        </Card>
      </div>
    </div>
  );
}
