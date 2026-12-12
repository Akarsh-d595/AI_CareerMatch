import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Download, Eye, GitCompare, Search, Users } from "lucide-react";
import { api, downloadBlob, extractApiError } from "../../lib/api";
import type { CandidateSummary } from "../../types";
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

const STAGES = ["new", "reviewing", "shortlisted", "interview", "offer", "rejected", "hired"];

export function CandidatesPage() {
  const { toast } = useToast();
  const [candidates, setCandidates] = useState<CandidateSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [skillFilter, setSkillFilter] = useState("");
  const [eduFilter, setEduFilter] = useState("");
  const [stageFilter, setStageFilter] = useState("");
  const [minExp, setMinExp] = useState("");
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [compareData, setCompareData] = useState<any[] | null>(null);

  const loadCandidates = async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = {};
      if (search) params.search = search;
      if (skillFilter) params.skill = skillFilter;
      if (eduFilter) params.education = eduFilter;
      if (stageFilter) params.stage = stageFilter;
      if (minExp) params.min_experience = minExp;
      const resp = await api.get<CandidateSummary[]>("/candidates", { params });
      setCandidates(resp.data);
    } catch (err) {
      toast(extractApiError(err), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCandidates();
  }, [stageFilter]);

  const handleStageChange = async (id: number, hiring_stage: string) => {
    try {
      await api.patch(`/candidates/${id}/stage`, { hiring_stage });
      setCandidates((prev) =>
        prev.map((c) => (c.id === id ? { ...c, hiring_stage } : c))
      );
      toast(`Stage updated to ${hiring_stage}`, "success");
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  const toggleSelect = (id: number) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : prev.length < 6 ? [...prev, id] : prev
    );
  };

  const handleCompare = async () => {
    if (selectedIds.length < 2) {
      toast("Select at least 2 candidates to compare", "info");
      return;
    }
    try {
      const resp = await api.post("/candidates/compare", { candidate_ids: selectedIds });
      setCompareData(resp.data.candidates);
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Candidates</h1>
          <p className="text-sm text-slate-500">Search, filter, compare, and advance candidates through hiring stages.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => downloadBlob("/candidates/export/csv", "candidates.csv")}
          >
            <Download className="h-4 w-4" /> Export CSV
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => downloadBlob("/candidates/export/xlsx", "candidates.xlsx")}
          >
            <Download className="h-4 w-4" /> Export Excel
          </Button>
          <Button
            variant="secondary"
            size="sm"
            disabled={selectedIds.length < 2}
            onClick={handleCompare}
          >
            <GitCompare className="h-4 w-4" /> Compare ({selectedIds.length})
          </Button>
        </div>
      </div>

      <Card className="p-4">
        <div className="grid grid-cols-1 md:grid-cols-6 gap-3">
          <Input
            placeholder="Search name or headline..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="md:col-span-2"
          />
          <Input
            placeholder="Filter by skill (e.g. Python)"
            value={skillFilter}
            onChange={(e) => setSkillFilter(e.target.value)}
          />
          <Input
            placeholder="Education (e.g. Master)"
            value={eduFilter}
            onChange={(e) => setEduFilter(e.target.value)}
          />
          <Input
            type="number"
            min="0"
            placeholder="Min Exp (yrs)"
            value={minExp}
            onChange={(e) => setMinExp(e.target.value)}
          />
          <div className="flex gap-2">
            <Select value={stageFilter} onChange={(e) => setStageFilter(e.target.value)}>
              <option value="">All Stages</option>
              {STAGES.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </Select>
            <Button onClick={loadCandidates} size="md">
              <Search className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </Card>

      {compareData && (
        <Card className="border-brand-200 bg-brand-50/30">
          <div className="flex justify-between items-center mb-4">
            <h2 className="font-semibold text-slate-900">Side-by-Side Candidate Comparison</h2>
            <Button variant="ghost" size="sm" onClick={() => setCompareData(null)}>Close</Button>
          </div>
          <div className="grid md:grid-cols-3 gap-4">
            {compareData.map((c) => (
              <div key={c.id} className="rounded-xl bg-white border border-slate-200 p-4 space-y-2">
                <div className="font-semibold text-slate-900">{c.full_name}</div>
                <div className="text-xs text-slate-500">{c.headline || "Headline unknown"}</div>
                <div className="text-xs text-slate-700">
                  <b>Experience:</b> {c.total_experience_years ?? "Unknown"} yrs
                </div>
                <div className="text-xs text-slate-700">
                  <b>Stage:</b> {c.hiring_stage}
                </div>
                <div className="text-xs text-slate-700">
                  <b>Education:</b> {c.education.join(", ") || "Not extracted"}
                </div>
                <div className="flex flex-wrap gap-1 pt-1">
                  {c.skills.slice(0, 10).map((s: string) => (
                    <Badge key={s} variant="info">{s}</Badge>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      {loading ? (
        <LoadingState label="Loading candidates..." />
      ) : candidates.length === 0 ? (
        <EmptyState
          icon={<Users className="h-7 w-7" />}
          title="No candidates found"
          description="Upload resumes or adjust your search filters to view candidates."
          action={
            <Link to="/recruiter/upload">
              <Button>Upload Resumes</Button>
            </Link>
          }
        />
      ) : (
        <Card className="p-0 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3 w-10">Pick</th>
                  <th className="px-4 py-3">Candidate</th>
                  <th className="px-4 py-3">Skills</th>
                  <th className="px-4 py-3">Exp</th>
                  <th className="px-4 py-3">Stage</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {candidates.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3">
                      <input
                        type="checkbox"
                        checked={selectedIds.includes(c.id)}
                        onChange={() => toggleSelect(c.id)}
                        className="rounded border-slate-300"
                      />
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-semibold text-slate-900">{c.full_name}</div>
                      <div className="text-xs text-slate-500">{c.email || "Email unknown"}</div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-1 max-w-xs">
                        {c.skills.slice(0, 4).map((s) => (
                          <Badge key={s.id} variant="info">{s.canonical_name}</Badge>
                        ))}
                        {c.skills.length > 4 && <Badge>+{c.skills.length - 4}</Badge>}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-slate-700">
                      {c.total_experience_years !== null && c.total_experience_years !== undefined
                        ? `${c.total_experience_years} yrs`
                        : "Unknown"}
                    </td>
                    <td className="px-4 py-3">
                      <Select
                        value={c.hiring_stage}
                        onChange={(e) => handleStageChange(c.id, e.target.value)}
                        className="py-1 text-xs w-32"
                      >
                        {STAGES.map((s) => (
                          <option key={s} value={s}>{s}</option>
                        ))}
                      </Select>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Link to={`/recruiter/candidates/${c.id}`}>
                        <Button variant="outline" size="sm">
                          <Eye className="h-3.5 w-3.5" /> View
                        </Button>
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
