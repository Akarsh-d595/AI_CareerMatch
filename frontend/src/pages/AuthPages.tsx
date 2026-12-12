import React, { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ArrowLeft, KeyRound, ShieldCheck } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { api, extractApiError } from "../lib/api";
import { Button, Card, Input, Select, useToast } from "../components/ui";

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const { toast } = useToast();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const user = await login(email, password);
      toast(`Welcome back, ${user.full_name}`, "success");
      navigate(user.role === "job_seeker" ? "/seeker/overview" : "/recruiter/overview");
    } catch (err) {
      toast(extractApiError(err, "Login failed"), "error");
    } finally {
      setLoading(false);
    }
  };

  const quickFill = (demoEmail: string, demoPass: string) => {
    setEmail(demoEmail);
    setPassword(demoPass);
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col items-center justify-center p-4">
      <div className="w-full max-w-md space-y-5">
        <Link to="/" className="inline-flex items-center gap-1.5 text-sm text-slate-600 hover:text-slate-900">
          <ArrowLeft className="h-4 w-4" /> Back to Home
        </Link>
        <Card className="p-7">
          <div className="mb-6">
            <h1 className="text-2xl font-bold text-slate-900">Sign in to AI CareerMatch</h1>
            <p className="text-sm text-slate-500 mt-1">
              Access your recruiter screening or job seeker workspace.
            </p>
          </div>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Email</label>
              <Input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
              />
            </div>
            <div>
              <div className="flex justify-between items-center mb-1">
                <label className="block text-xs font-medium text-slate-700">Password</label>
                <Link to="/forgot-password" className="text-xs text-brand-600 hover:underline">
                  Forgot password?
                </Link>
              </div>
              <Input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
              />
            </div>
            <Button type="submit" loading={loading} className="w-full">
              Sign In
            </Button>
          </form>

          <div className="mt-6 border-t border-slate-200 pt-5">
            <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2.5">
              Demo Credentials (Seeded)
            </div>
            <div className="grid grid-cols-3 gap-2 text-xs">
              <button
                type="button"
                onClick={() => quickFill("recruiter@careermatch.dev", "Recruiter123!")}
                className="rounded-xl border border-slate-200 p-2 hover:bg-slate-50 text-left"
              >
                <div className="font-semibold text-slate-800">Recruiter</div>
                <div className="text-[11px] text-slate-500 truncate">recruiter@...</div>
              </button>
              <button
                type="button"
                onClick={() => quickFill("seeker@careermatch.dev", "Seeker123!")}
                className="rounded-xl border border-slate-200 p-2 hover:bg-slate-50 text-left"
              >
                <div className="font-semibold text-slate-800">Job Seeker</div>
                <div className="text-[11px] text-slate-500 truncate">seeker@...</div>
              </button>
              <button
                type="button"
                onClick={() => quickFill("admin@careermatch.dev", "Admin123!")}
                className="rounded-xl border border-slate-200 p-2 hover:bg-slate-50 text-left"
              >
                <div className="font-semibold text-slate-800">Admin</div>
                <div className="text-[11px] text-slate-500 truncate">admin@...</div>
              </button>
            </div>
          </div>

          <p className="mt-5 text-center text-sm text-slate-600">
            New here?{" "}
            <Link to="/register" className="font-semibold text-brand-600 hover:underline">
              Create an account
            </Link>
          </p>
        </Card>
      </div>
    </div>
  );
}

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const { toast } = useToast();
  const [params] = useSearchParams();

  const initialRole = params.get("role") === "recruiter" ? "recruiter" : "job_seeker";
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<"recruiter" | "job_seeker">(initialRole);
  const [companyName, setCompanyName] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const user = await register({
        email,
        password,
        full_name: fullName,
        role,
        company_name: role === "recruiter" ? companyName : undefined,
      });
      toast("Account created successfully!", "success");
      navigate(user.role === "job_seeker" ? "/seeker/overview" : "/recruiter/overview");
    } catch (err) {
      toast(extractApiError(err, "Registration failed"), "error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col items-center justify-center p-4">
      <div className="w-full max-w-md space-y-5">
        <Link to="/" className="inline-flex items-center gap-1.5 text-sm text-slate-600 hover:text-slate-900">
          <ArrowLeft className="h-4 w-4" /> Back to Home
        </Link>
        <Card className="p-7">
          <h1 className="text-2xl font-bold text-slate-900">Create your account</h1>
          <p className="text-sm text-slate-500 mt-1 mb-5">
            Choose your workspace role to get started.
          </p>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Account Type</label>
              <Select
                value={role}
                onChange={(e) => setRole(e.target.value as "recruiter" | "job_seeker")}
              >
                <option value="job_seeker">Job Seeker / Candidate</option>
                <option value="recruiter">Recruiter / Hiring Team</option>
              </Select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Full Name</label>
              <Input
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Jane Doe"
              />
            </div>
            {role === "recruiter" && (
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Company Name</label>
                <Input
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                  placeholder="Acme Recruiting"
                />
              </div>
            )}
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Email</label>
              <Input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="jane@example.com"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">
                Password (min 8 characters)
              </label>
              <Input
                type="password"
                minLength={8}
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
              />
            </div>
            <Button type="submit" loading={loading} className="w-full">
              Create Account
            </Button>
          </form>
          <p className="mt-5 text-center text-sm text-slate-600">
            Already have an account?{" "}
            <Link to="/login" className="font-semibold text-brand-600 hover:underline">
              Sign in
            </Link>
          </p>
        </Card>
      </div>
    </div>
  );
}

export function ForgotPasswordPage() {
  const { toast } = useToast();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [step, setStep] = useState<"request" | "reset">("request");
  const [loading, setLoading] = useState(false);

  const requestReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const resp = await api.post("/auth/forgot-password", { email });
      toast(resp.data.message, "success");
      if (resp.data.reset_token_preview) {
        setToken(resp.data.reset_token_preview);
      }
      setStep("reset");
    } catch (err) {
      toast(extractApiError(err), "error");
    } finally {
      setLoading(false);
    }
  };

  const confirmReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await api.post("/auth/reset-password", { token, new_password: newPassword });
      toast("Password updated! Please sign in.", "success");
      navigate("/login");
    } catch (err) {
      toast(extractApiError(err), "error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col items-center justify-center p-4">
      <div className="w-full max-w-md space-y-4">
        <Link to="/login" className="inline-flex items-center gap-1.5 text-sm text-slate-600">
          <ArrowLeft className="h-4 w-4" /> Back to Sign In
        </Link>
        <Card className="p-7">
          <div className="flex items-center gap-2 mb-3">
            <KeyRound className="h-5 w-5 text-brand-600" />
            <h1 className="text-xl font-bold text-slate-900">Reset Password</h1>
          </div>
          {step === "request" ? (
            <form onSubmit={requestReset} className="space-y-4">
              <p className="text-sm text-slate-500">
                Enter your account email to receive a password reset token.
              </p>
              <Input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
              />
              <Button type="submit" loading={loading} className="w-full">
                Request Reset Token
              </Button>
            </form>
          ) : (
            <form onSubmit={confirmReset} className="space-y-4">
              <div className="rounded-xl bg-brand-50 border border-brand-200 p-3 text-xs text-brand-800 flex gap-2">
                <ShieldCheck className="h-4 w-4 shrink-0 mt-0.5" />
                <span>Enter your reset token (auto-filled in development debug mode) and new password.</span>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Reset Token</label>
                <Input required value={token} onChange={(e) => setToken(e.target.value)} />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">New Password</label>
                <Input
                  type="password"
                  minLength={8}
                  required
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                />
              </div>
              <Button type="submit" loading={loading} className="w-full">
                Reset Password
              </Button>
            </form>
          )}
        </Card>
      </div>
    </div>
  );
}
