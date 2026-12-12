import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Save, Trash2 } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { api, extractApiError } from "../../lib/api";
import type { CandidateDetail } from "../../types";
import {
  Button,
  Card,
  ConfirmDialog,
  Input,
  LoadingState,
  Select,
  Textarea,
  useToast,
} from "../../components/ui";

export function ProfileSettingsPage() {
  const { logout } = useAuth();
  const navigate = useNavigate();
  const { toast } = useToast();

  const [profile, setProfile] = useState<CandidateDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);

  useEffect(() => {
    api
      .get<CandidateDetail>("/candidates/me/profile")
      .then((res) => setProfile(res.data))
      .catch((err) => toast(extractApiError(err), "error"))
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!profile) return;
    setSaving(true);
    try {
      await api.patch(`/candidates/${profile.id}`, {
        full_name: profile.full_name,
        phone: profile.phone,
        location: profile.location,
        preferred_work_mode: profile.preferred_work_mode,
        headline: profile.headline,
        summary: profile.summary,
        total_experience_years: profile.total_experience_years,
        linkedin_url: profile.linkedin_url,
        github_url: profile.github_url,
        portfolio_url: profile.portfolio_url,
      });
      toast("Profile updated and job recommendations refreshed", "success");
    } catch (err) {
      toast(extractApiError(err), "error");
    } finally {
      setSaving(false);
    }
  };

  const deleteAccount = async () => {
    try {
      await api.delete("/auth/account");
      await logout();
      toast("Account and resume data deleted", "info");
      navigate("/");
    } catch (err) {
      toast(extractApiError(err), "error");
    }
  };

  if (loading || !profile) return <LoadingState label="Loading profile settings..." />;

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Profile Settings</h1>
        <p className="text-sm text-slate-500">
          Edit your location, work-mode preferences, and personal details to tune job recommendations.
        </p>
      </div>

      <Card>
        <form onSubmit={handleSave} className="space-y-4">
          <div className="grid md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Full Name</label>
              <Input
                value={profile.full_name}
                onChange={(e) => setProfile({ ...profile, full_name: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Headline</label>
              <Input
                value={profile.headline || ""}
                onChange={(e) => setProfile({ ...profile, headline: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Location</label>
              <Input
                value={profile.location || ""}
                onChange={(e) => setProfile({ ...profile, location: e.target.value })}
                placeholder="San Francisco, CA"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Preferred Work Mode</label>
              <Select
                value={profile.preferred_work_mode}
                onChange={(e) => setProfile({ ...profile, preferred_work_mode: e.target.value })}
              >
                <option value="any">Any</option>
                <option value="remote">Remote</option>
                <option value="hybrid">Hybrid</option>
                <option value="onsite">On-site</option>
              </Select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Years of Experience</label>
              <Input
                type="number"
                step="0.5"
                min="0"
                value={profile.total_experience_years ?? ""}
                onChange={(e) =>
                  setProfile({
                    ...profile,
                    total_experience_years: e.target.value ? Number(e.target.value) : null,
                  })
                }
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Phone</label>
              <Input
                value={profile.phone || ""}
                onChange={(e) => setProfile({ ...profile, phone: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">LinkedIn URL</label>
              <Input
                value={profile.linkedin_url || ""}
                onChange={(e) => setProfile({ ...profile, linkedin_url: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">GitHub URL</label>
              <Input
                value={profile.github_url || ""}
                onChange={(e) => setProfile({ ...profile, github_url: e.target.value })}
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Professional Summary</label>
            <Textarea
              rows={4}
              value={profile.summary || ""}
              onChange={(e) => setProfile({ ...profile, summary: e.target.value })}
            />
          </div>

          <Button type="submit" loading={saving}>
            <Save className="h-4 w-4" /> Save Changes
          </Button>
        </form>
      </Card>

      <Card className="border-rose-200 bg-rose-50/40">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="font-semibold text-rose-900">Privacy &amp; Account Deletion</h2>
            <p className="text-xs text-rose-700 mt-0.5">
              Permanently delete your account, candidate profile, and uploaded resume files.
            </p>
          </div>
          <Button variant="danger" size="sm" onClick={() => setConfirmDelete(true)}>
            <Trash2 className="h-4 w-4" /> Delete My Account
          </Button>
        </div>
      </Card>

      <ConfirmDialog
        open={confirmDelete}
        title="Permanently Delete Account?"
        description="This deletes your account, profile, applications, and stored resumes. This cannot be undone."
        confirmLabel="Delete Forever"
        danger
        onConfirm={deleteAccount}
        onCancel={() => setConfirmDelete(false)}
      />
    </div>
  );
}
