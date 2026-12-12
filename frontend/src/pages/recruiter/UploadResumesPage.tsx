import React, { useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, FileUp, Upload, XCircle } from "lucide-react";
import { api, extractApiError } from "../../lib/api";
import { Badge, Button, Card, useToast } from "../../components/ui";

interface UploadResult {
  filename: string;
  status: string;
  resume_id?: number;
  candidate_id?: number;
  error?: string;
}

export function UploadResumesPage() {
  const { toast } = useToast();
  const [files, setFiles] = useState<File[]>([]);
  const [uploading, setUploading] = useState(false);
  const [results, setResults] = useState<UploadResult[]>([]);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      setFiles(Array.from(e.target.files));
    }
  };

  const handleUpload = async () => {
    if (files.length === 0) return;
    setUploading(true);
    setResults([]);
    try {
      if (files.length === 1) {
        const fd = new FormData();
        fd.append("file", files[0]);
        const resp = await api.post("/resumes/upload", fd);
        setResults([
          {
            filename: files[0].name,
            status: "completed",
            resume_id: resp.data.id,
            candidate_id: resp.data.candidate_id,
          },
        ]);
        toast("Resume uploaded and parsed successfully", "success");
      } else {
        const fd = new FormData();
        files.forEach((f) => fd.append("files", f));
        const resp = await api.post<UploadResult[]>("/resumes/bulk-upload", fd);
        setResults(resp.data);
        const okCount = resp.data.filter((r) => r.status === "completed").length;
        toast(`Processed ${okCount}/${resp.data.length} resumes`, "success");
      }
      setFiles([]);
    } catch (err) {
      toast(extractApiError(err, "Upload failed"), "error");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Upload Resumes</h1>
        <p className="text-sm text-slate-500">
          Upload individual or bulk resumes in PDF, DOCX, PNG, JPG/JPEG, or scanned PDF format.
        </p>
      </div>

      <Card className="p-8 border-dashed border-2 border-slate-300 text-center">
        <FileUp className="h-10 w-10 text-brand-600 mx-auto mb-3" />
        <h2 className="font-semibold text-slate-900">Select one or multiple resume files</h2>
        <p className="text-xs text-slate-500 mt-1 mb-4">
          Max 10 MB per file. Digital PDFs use PyMuPDF; scanned PDFs and images use Tesseract OCR.
        </p>
        <input
          type="file"
          multiple
          accept=".pdf,.docx,.png,.jpg,.jpeg"
          onChange={handleFileChange}
          className="block mx-auto text-sm text-slate-600 file:mr-4 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-sm file:font-semibold file:bg-brand-50 file:text-brand-700 hover:file:bg-brand-100"
        />

        {files.length > 0 && (
          <div className="mt-6 text-left max-w-lg mx-auto space-y-2">
            <div className="text-xs font-semibold text-slate-600">Selected ({files.length}):</div>
            {files.map((f, i) => (
              <div key={i} className="flex justify-between text-xs bg-slate-50 rounded-lg px-3 py-2">
                <span className="truncate font-medium">{f.name}</span>
                <span className="text-slate-500">{(f.size / 1024).toFixed(1)} KB</span>
              </div>
            ))}
            <div className="pt-3 text-center">
              <Button onClick={handleUpload} loading={uploading}>
                <Upload className="h-4 w-4" /> Parse &amp; Import {files.length} Resume(s)
              </Button>
            </div>
          </div>
        )}
      </Card>

      {results.length > 0 && (
        <Card>
          <h3 className="font-semibold text-slate-900 mb-3">Parsing Results</h3>
          <div className="space-y-2">
            {results.map((r, idx) => (
              <div
                key={idx}
                className="flex items-center justify-between rounded-xl border border-slate-100 p-3 text-sm"
              >
                <div className="flex items-center gap-2.5">
                  {r.status === "completed" ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                  ) : (
                    <XCircle className="h-4 w-4 text-rose-600" />
                  )}
                  <span className="font-medium">{r.filename}</span>
                  {r.error && <span className="text-xs text-rose-600">{r.error}</span>}
                </div>
                {r.candidate_id ? (
                  <Link to={`/recruiter/candidates/${r.candidate_id}`}>
                    <Button variant="outline" size="sm">View Profile</Button>
                  </Link>
                ) : (
                  <Badge variant="danger">Failed</Badge>
                )}
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
