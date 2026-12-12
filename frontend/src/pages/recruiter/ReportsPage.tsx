import React, { useEffect, useState } from "react";
import { Download, FileText } from "lucide-react";
import { api, downloadBlob, extractApiError } from "../../lib/api";
import type { CandidateSummary } from "../../types";
import { Button, Card, LoadingState, useToast } from "../../components/ui";

export function ReportsPage() {
  const { toast } = useToast();
  const [candidates, setCandidates] = useState<CandidateSummary[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<CandidateSummary[]>("/candidates")
      .then((res) => setCandidates(res.data))
      .catch((err) => toast(extractApiError(err), "error"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState label="Preparing reports..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Reports &amp; Exports</h1>
        <p className="text-sm text-slate-500">
          Export candidate tables to CSV/Excel or generate individual PDF evaluation reports.
        </p>
      </div>

      <div className="grid md:grid-cols-2 gap-4">
        <Card className="flex items-center justify-between">
          <div>
            <h3 className="font-semibold text-slate-900">Candidate Roster (CSV)</h3>
            <p className="text-xs text-slate-500">UTF-8 spreadsheet compatible export</p>
          </div>
          <Button variant="outline" onClick={() => downloadBlob("/candidates/export/csv", "candidates.csv")}>
            <Download className="h-4 w-4" /> Download CSV
          </Button>
        </Card>
        <Card className="flex items-center justify-between">
          <div>
            <h3 className="font-semibold text-slate-900">Candidate Roster (Excel .xlsx)</h3>
            <p className="text-xs text-slate-500">Formatted workbook with skills and links</p>
          </div>
          <Button onClick={() => downloadBlob("/candidates/export/xlsx", "candidates.xlsx")}>
            <Download className="h-4 w-4" /> Download Excel
          </Button>
        </Card>
      </div>

      <Card>
        <h2 className="font-semibold text-slate-900 mb-4">Individual Candidate PDF Reports</h2>
        {candidates.length === 0 ? (
          <p className="text-sm text-slate-500">No candidates available for PDF report generation.</p>
        ) : (
          <div className="divide-y divide-slate-100">
            {candidates.map((c) => (
              <div key={c.id} className="py-3 flex items-center justify-between">
                <div>
                  <div className="font-medium text-sm text-slate-900">{c.full_name}</div>
                  <div className="text-xs text-slate-500">
                    Stage: {c.hiring_stage} • {c.skills.length} extracted skills
                  </div>
                </div>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() =>
                    downloadBlob(`/candidates/${c.id}/report/pdf`, `candidate_${c.id}_report.pdf`)
                  }
                >
                  <FileText className="h-4 w-4" /> PDF Report
                </Button>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
