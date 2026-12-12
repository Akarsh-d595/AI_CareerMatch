import React, { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  BarChart3,
  Bell,
  Bookmark,
  Briefcase,
  ClipboardCheck,
  FileSearch,
  FileText,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  Sparkles,
  Target,
  Upload,
  UserCog,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { cn } from "./ui";

interface NavItem {
  to: string;
  label: string;
  icon: React.ReactNode;
}

const RECRUITER_NAV: NavItem[] = [
  { to: "/recruiter/overview", label: "Overview", icon: <LayoutDashboard className="h-4 w-4" /> },
  { to: "/recruiter/candidates", label: "Candidates", icon: <Users className="h-4 w-4" /> },
  { to: "/recruiter/upload", label: "Upload Resumes", icon: <Upload className="h-4 w-4" /> },
  { to: "/recruiter/jobs", label: "Job Descriptions", icon: <Briefcase className="h-4 w-4" /> },
  { to: "/recruiter/matching", label: "Candidate Matching", icon: <Target className="h-4 w-4" /> },
  { to: "/recruiter/reports", label: "Reports", icon: <BarChart3 className="h-4 w-4" /> },
  { to: "/recruiter/settings", label: "Settings", icon: <Settings className="h-4 w-4" /> },
];

const SEEKER_NAV: NavItem[] = [
  { to: "/seeker/overview", label: "Overview", icon: <LayoutDashboard className="h-4 w-4" /> },
  { to: "/seeker/resume", label: "My Resume", icon: <FileText className="h-4 w-4" /> },
  { to: "/seeker/analysis", label: "Resume Analysis", icon: <FileSearch className="h-4 w-4" /> },
  { to: "/seeker/recommended", label: "Recommended Jobs", icon: <Sparkles className="h-4 w-4" /> },
  { to: "/seeker/saved", label: "Saved Jobs", icon: <Bookmark className="h-4 w-4" /> },
  { to: "/seeker/applications", label: "Applications", icon: <ClipboardCheck className="h-4 w-4" /> },
  { to: "/seeker/notifications", label: "Notifications", icon: <Bell className="h-4 w-4" /> },
  { to: "/seeker/settings", label: "Profile Settings", icon: <UserCog className="h-4 w-4" /> },
];

export function DashboardLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const isRecruiterOrAdmin = user?.role === "recruiter" || user?.role === "admin";
  const navItems = isRecruiterOrAdmin ? RECRUITER_NAV : SEEKER_NAV;

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const sidebarContent = (
    <div className="flex h-full flex-col justify-between bg-slate-900 text-slate-100 p-4">
      <div>
        <div className="flex items-center justify-between px-2 py-2 mb-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-600 text-white font-bold">
              CM
            </div>
            <div>
              <div className="text-sm font-bold tracking-tight">AI CareerMatch</div>
              <div className="text-[11px] text-slate-400 capitalize">
                {user?.role?.replace("_", " ")} Portal
              </div>
            </div>
          </div>
          <button className="lg:hidden text-slate-400" onClick={() => setMobileOpen(false)}>
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="space-y-1">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors",
                  isActive
                    ? "bg-brand-600 text-white shadow-sm"
                    : "text-slate-300 hover:bg-slate-800 hover:text-white"
                )
              }
            >
              {item.icon}
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>
      </div>

      <div className="border-t border-slate-800 pt-4">
        <div className="px-2 mb-3">
          <div className="text-xs font-semibold text-white truncate">{user?.full_name}</div>
          <div className="text-[11px] text-slate-400 truncate">{user?.email}</div>
        </div>
        <button
          onClick={handleLogout}
          className="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-sm text-slate-300 hover:bg-slate-800 hover:text-white transition-colors"
        >
          <LogOut className="h-4 w-4" />
          <span>Sign Out</span>
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 border-r border-slate-200">
        <div className="sticky top-0 h-screen">{sidebarContent}</div>
      </aside>

      {/* Mobile Sidebar */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="w-64 h-full">{sidebarContent}</div>
          <div className="flex-1 bg-slate-900/50" onClick={() => setMobileOpen(false)} />
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-slate-200 bg-white/90 backdrop-blur px-4 py-3 lg:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden rounded-lg p-1.5 text-slate-600 hover:bg-slate-100"
            >
              <Menu className="h-5 w-5" />
            </button>
            <span className="text-sm font-medium text-slate-600">
              {isRecruiterOrAdmin ? "Recruiter & Screening Workspace" : "Candidate Career Workspace"}
            </span>
          </div>
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <span className="inline-flex h-2 w-2 rounded-full bg-emerald-500" />
            <span>AI Scoring: Explainable & Human-Reviewed</span>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
