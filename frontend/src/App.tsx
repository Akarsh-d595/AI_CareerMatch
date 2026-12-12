import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { LoadingState, ToastProvider } from "./components/ui";
import { DashboardLayout } from "./components/DashboardLayout";
import { JobSeekerLandingPage, LandingPage, RecruiterLandingPage } from "./pages/LandingPages";
import { ForgotPasswordPage, LoginPage, RegisterPage } from "./pages/AuthPages";
import { RecruiterOverview } from "./pages/recruiter/RecruiterOverview";
import { CandidatesPage } from "./pages/recruiter/CandidatesPage";
import { CandidateDetailPage } from "./pages/recruiter/CandidateDetailPage";
import { UploadResumesPage } from "./pages/recruiter/UploadResumesPage";
import { JobDescriptionsPage } from "./pages/recruiter/JobDescriptionsPage";
import { CandidateMatchingPage } from "./pages/recruiter/CandidateMatchingPage";
import { ReportsPage } from "./pages/recruiter/ReportsPage";
import { SettingsPage } from "./pages/recruiter/SettingsPage";
import { SeekerOverview } from "./pages/seeker/SeekerOverview";
import { MyResumePage } from "./pages/seeker/MyResumePage";
import { ResumeAnalysisPage } from "./pages/seeker/ResumeAnalysisPage";
import { RecommendedJobsPage } from "./pages/seeker/RecommendedJobsPage";
import { SavedJobsPage } from "./pages/seeker/SavedJobsPage";
import { ApplicationsPage } from "./pages/seeker/ApplicationsPage";
import { NotificationsPage } from "./pages/seeker/NotificationsPage";
import { ProfileSettingsPage } from "./pages/seeker/ProfileSettingsPage";
import type { UserRole } from "./types";

function ProtectedRoute({
  allowedRoles,
  children,
}: {
  allowedRoles: UserRole[];
  children: React.ReactNode;
}) {
  const { user, loading } = useAuth();
  if (loading) return <LoadingState label="Authenticating..." />;
  if (!user) return <Navigate to="/login" replace />;
  if (!allowedRoles.includes(user.role)) {
    return (
      <Navigate
        to={user.role === "job_seeker" ? "/seeker/overview" : "/recruiter/overview"}
        replace
      />
    );
  }
  return <>{children}</>;
}

export function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/recruiters" element={<RecruiterLandingPage />} />
            <Route path="/job-seekers" element={<JobSeekerLandingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />

            {/* Recruiter & Admin Routes */}
            <Route
              path="/recruiter"
              element={
                <ProtectedRoute allowedRoles={["recruiter", "admin"]}>
                  <DashboardLayout />
                </ProtectedRoute>
              }
            >
              <Route index element={<Navigate to="overview" replace />} />
              <Route path="overview" element={<RecruiterOverview />} />
              <Route path="candidates" element={<CandidatesPage />} />
              <Route path="candidates/:id" element={<CandidateDetailPage />} />
              <Route path="upload" element={<UploadResumesPage />} />
              <Route path="jobs" element={<JobDescriptionsPage />} />
              <Route path="matching" element={<CandidateMatchingPage />} />
              <Route path="reports" element={<ReportsPage />} />
              <Route path="settings" element={<SettingsPage />} />
            </Route>

            {/* Job Seeker Routes */}
            <Route
              path="/seeker"
              element={
                <ProtectedRoute allowedRoles={["job_seeker"]}>
                  <DashboardLayout />
                </ProtectedRoute>
              }
            >
              <Route index element={<Navigate to="overview" replace />} />
              <Route path="overview" element={<SeekerOverview />} />
              <Route path="resume" element={<MyResumePage />} />
              <Route path="analysis" element={<ResumeAnalysisPage />} />
              <Route path="recommended" element={<RecommendedJobsPage />} />
              <Route path="saved" element={<SavedJobsPage />} />
              <Route path="applications" element={<ApplicationsPage />} />
              <Route path="notifications" element={<NotificationsPage />} />
              <Route path="settings" element={<ProfileSettingsPage />} />
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ToastProvider>
  );
}

export default App;
