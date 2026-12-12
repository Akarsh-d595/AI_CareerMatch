import React, { useEffect, useState } from "react";
import { FileText, RefreshCw, Trash2, Upload } from "lucide-react";
import { api, downloadBlob, extractApiError } from "../../lib/api";
import type { ResumeItem } from "../../types";
import {
  Badge,
  Button,
  Card,
  ConfirmDialog,
  EmptyState,
  LoadingState,
  useToast,
} from "../../components/ui";

export function MyResumePage() {
  const { toast } = useToast();
  const [resumes, setResumes] = useState<ResumeItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [deleteId, setDeleteId] = useState<number | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const resp = await api.get<ResumeItem[]>("/resumes");
      setResumes(resp.data);
    } catch (err) {
      toast(extractApiError(err), "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      await api.post("/resumes/upload", fd);
      toast("Resume uploaded, parsed, and recommendations refreshed!", "success");
      load();
    } catch (err) {
      toast(extractApiError(err, "Upload failed"), "error");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const reprocess = async (id: number) => {
    try {
      await api.post(`/resumes/${id}/reprocess`);
      toast("Resume reprocessed", "success");
      load();
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  const confirmDelete = async () => {
    if (!deleteId) return;
    try {
      await api.delete(`/resumes/${deleteId}`);
      toast("Resume deleted", "success");
      setDeleteId(null);
      load();
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">My Resume</h1>
        <p className="text-sm text-slate-500">
          Upload or replace your resume (PDF, DOCX, PNG, JPG/JPEG, or scanned PDF).
        </p>
      </div>

      <Card className="p-6 flex flex-wrap items-center justify-between gap-4 border-dashed border-2 border-slate-300">
        <div>
          <h2 className="font-semibold text-slate-900">Upload or Replace Resume</h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Uploading automatically extracts skills, sections, and refreshes your job matches.
          </p>
        </div>
        <label className="cursor-pointer">
          <input
            type="file"
            accept=".pdf,.docx,.png,.jpg,.jpeg"
            className="hidden"
            onChange={handleUpload}
            disabled={uploading}
          />
          <span className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-brand-700">
            <Upload className="h-4 w-4" />
            {uploading ? "Processing..." : "Choose Resume File"}
          </span>
        </label>
      </Card>

      {loading ? (
        <LoadingState label="Loading your resumes..." />
      ) : resumes.length === 0 ? (
        <EmptyState
          icon={<FileText className="h-7 w-7" />}
          title="No resume uploaded yet"
          description="Upload your resume above to automatically extract your skills and receive personalized job recommendations."
        />
      ) : (
        <div className="space-y-4">
          {resumes.map((r) => (
            <Card key={r.id} className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-slate-900">{r.original_filename}</span>
                    {r.is_primary && <Badge variant="success">Primary</Badge>}
                    <Badge variant="info">{r.extraction_method || r.file_type}</Badge>
                  </div>
                  <div className="text-xs text-slate-500 mt-0.5">
                    {(r.file_size_bytes / 1024).toFixed(1)} KB • Uploaded{" "}
                    {new Date(r.created_at).toLocaleString()}
                  </div>
                </div>
                <div className="flex gap-2">
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => downloadBlob(`/resumes/${r.id}/download`, r.original_filename)}
                  >
                    Download
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => reprocess(r.id)}>
                    <RefreshCw className="h-3.5 w-3.5" /> Reprocess
                  </Button>
                  <Button size="sm" variant="danger" onClick={() => setDeleteId(r.id)}>
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </div>
              {r.raw_text && (
                <details className="text-xs">
                  <summary className="cursor-pointer font-medium text-brand-600">
                    View Extracted Text Preview
                  </summary>
                  <pre className="mt-2 max-h-56 overflow-y-auto whitespace-pre-wrap rounded-xl bg-slate-50 p-3 text-slate-700">
                    {r.raw_text}
                  </pre>
                </details>
              )}
            </Card>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={deleteId !== null}
        title="Delete Resume?"
        description="This permanently removes the resume file and its parsed text from storage."
        confirmLabel="Delete"
        danger
        onConfirm={confirmDelete}
        onCancel={() => setDeleteId(null)}
      />
    </div>
  );
}
