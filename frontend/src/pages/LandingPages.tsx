import React from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  Bell,
  Briefcase,
  CheckCircle2,
  FileSearch,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";
import { Button, Card } from "../components/ui";

function PublicNav() {
  return (
    <header className="border-b border-slate-200 bg-white/90 backdrop-blur sticky top-0 z-40">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-600 text-white font-bold">
            CM
          </div>
          <span className="font-bold text-slate-900 text-lg tracking-tight">AI CareerMatch</span>
        </Link>
        <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-slate-600">
          <Link to="/recruiters" className="hover:text-brand-600">For Recruiters</Link>
          <Link to="/job-seekers" className="hover:text-brand-600">For Job Seekers</Link>
        </nav>
        <div className="flex items-center gap-3">
          <Link to="/login">
            <Button variant="outline" size="sm">Sign In</Button>
          </Link>
          <Link to="/register">
            <Button size="sm">Get Started</Button>
          </Link>
        </div>
      </div>
    </header>
  );
}

export function LandingPage() {
  return (
    <div className="min-h-screen bg-slate-50">
      <PublicNav />
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-16 pb-20">
        <div className="max-w-3xl mx-auto text-center">
          <div className="inline-flex items-center gap-2 rounded-full bg-brand-50 border border-brand-200 px-3.5 py-1 text-xs font-semibold text-brand-700 mb-6">
            <Sparkles className="h-3.5 w-3.5" />
            Explainable NLP Resume Parsing & Ethical Talent Matching
          </div>
          <h1 className="text-4xl sm:text-5xl font-bold tracking-tight text-slate-900">
            Intelligent Resume Screening &amp; Personalized Job Discovery
          </h1>
          <p className="mt-5 text-lg text-slate-600 leading-relaxed">
            AI CareerMatch combines deterministic document extraction, OCR, spaCy NLP, and
            semantic embeddings with transparent scoring breakdowns—keeping final decisions in human hands.
          </p>
          <div className="mt-8 flex flex-wrap justify-center gap-4">
            <Link to="/recruiters">
              <Button size="lg">
                Recruiter Portal <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
            <Link to="/job-seekers">
              <Button variant="outline" size="lg">
                Job Seeker Portal <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          </div>
        </div>

        <div className="mt-16 grid md:grid-cols-3 gap-6">
          <Card>
            <FileSearch className="h-8 w-8 text-brand-600 mb-3" />
            <h3 className="font-semibold text-slate-900 text-lg">Multi-Format Resume Parser</h3>
            <p className="mt-2 text-sm text-slate-600">
              Extracts structured sections, regex evidence, and skills from PDF, DOCX, PNG, JPG, and
              scanned PDFs via PyMuPDF and Tesseract OCR without inventing missing fields.
            </p>
          </Card>
          <Card>
            <BarChart3 className="h-8 w-8 text-brand-600 mb-3" />
            <h3 className="font-semibold text-slate-900 text-lg">Transparent Compatibility Scoring</h3>
            <p className="mt-2 text-sm text-slate-600">
              Configurable weights across required skills, preferred skills, semantic similarity,
              experience, and education with clear matched/missing skill explanations.
            </p>
          </Card>
          <Card>
            <ShieldCheck className="h-8 w-8 text-brand-600 mb-3" />
            <h3 className="font-semibold text-slate-900 text-lg">Privacy &amp; Fairness First</h3>
            <p className="mt-2 text-sm text-slate-600">
              Role-isolated candidate storage, zero protected-attribute inference, no auto-rejection,
              and automated job discovery from permitted APIs and labeled demo sources.
            </p>
          </Card>
        </div>
      </section>
    </div>
  );
}

export function RecruiterLandingPage() {
  return (
    <div className="min-h-screen bg-slate-50">
      <PublicNav />
      <section className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="grid lg:grid-cols-2 gap-12 items-center">
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-brand-600">
              For Recruiting Teams
            </span>
            <h1 className="mt-2 text-4xl font-bold text-slate-900">
              Screen Bulk Resumes Faster With Transparent Evidence
            </h1>
            <p className="mt-4 text-slate-600 text-base leading-relaxed">
              Upload single or bulk resumes, extract verified skills with synonym normalization,
              define weighted job descriptions, compare candidates side-by-side, and export Excel, CSV,
              or PDF evaluation reports.
            </p>
            <ul className="mt-6 space-y-3 text-sm text-slate-700">
              <li className="flex items-center gap-2.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
                Private tenant isolation: recruiters only access their own candidates
              </li>
              <li className="flex items-center gap-2.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
                Dynamic Skill Dictionary customizable without code changes
              </li>
              <li className="flex items-center gap-2.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
                Human-in-the-loop stage management from New to Hired
              </li>
            </ul>
            <div className="mt-8 flex gap-3">
              <Link to="/register?role=recruiter">
                <Button size="lg">Create Recruiter Account</Button>
              </Link>
              <Link to="/login">
                <Button variant="outline" size="lg">Try Recruiter Demo</Button>
              </Link>
            </div>
          </div>
          <Card className="p-8 bg-slate-900 text-white border-slate-800">
            <Users className="h-10 w-10 text-brand-400 mb-4" />
            <h3 className="text-xl font-semibold">Recruiter Workspace Includes</h3>
            <div className="mt-4 grid grid-cols-2 gap-4 text-sm text-slate-300">
              <div className="rounded-xl bg-slate-800 p-3.5">Bulk PDF/DOCX/OCR Upload</div>
              <div className="rounded-xl bg-slate-800 p-3.5">Weighted JD Matching</div>
              <div className="rounded-xl bg-slate-800 p-3.5">Side-by-Side Comparison</div>
              <div className="rounded-xl bg-slate-800 p-3.5">CSV, Excel &amp; PDF Exports</div>
            </div>
          </Card>
        </div>
      </section>
    </div>
  );
}

export function JobSeekerLandingPage() {
  return (
    <div className="min-h-screen bg-slate-50">
      <PublicNav />
      <section className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="grid lg:grid-cols-2 gap-12 items-center">
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-brand-600">
              For Job Seekers
            </span>
            <h1 className="mt-2 text-4xl font-bold text-slate-900">
              Understand Your Resume &amp; Discover Roles That Fit
            </h1>
            <p className="mt-4 text-slate-600 text-base leading-relaxed">
              Upload your resume to inspect detected sections, verify and correct extracted skills,
              receive personalized job matches with clear missing-skill insights, and track every
              application from Saved to Offer.
            </p>
            <ul className="mt-6 space-y-3 text-sm text-slate-700">
              <li className="flex items-center gap-2.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
                Personalized Excellent / Good / Potential match tiers
              </li>
              <li className="flex items-center gap-2.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
                Opt-in daily or weekly job alert digests &amp; saved job reminders
              </li>
              <li className="flex items-center gap-2.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
                Full data control: edit profile or delete resume/account anytime
              </li>
            </ul>
            <div className="mt-8 flex gap-3">
              <Link to="/register?role=job_seeker">
                <Button size="lg">Create Job Seeker Account</Button>
              </Link>
              <Link to="/login">
                <Button variant="outline" size="lg">Try Job Seeker Demo</Button>
              </Link>
            </div>
          </div>
          <Card className="p-8 bg-white border-slate-200">
            <div className="space-y-4">
              <div className="flex items-center gap-3">
                <Briefcase className="h-6 w-6 text-brand-600" />
                <div>
                  <div className="font-semibold text-slate-900">Recommended Jobs Engine</div>
                  <div className="text-xs text-slate-500">Exact, synonym, TF-IDF &amp; semantic matching</div>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <Bell className="h-6 w-6 text-brand-600" />
                <div>
                  <div className="font-semibold text-slate-900">Smart Job Alerts</div>
                  <div className="text-xs text-slate-500">Customizable match score threshold &amp; reminders</div>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <FileSearch className="h-6 w-6 text-brand-600" />
                <div>
                  <div className="font-semibold text-slate-900">Interactive Resume Analysis</div>
                  <div className="text-xs text-slate-500">Verify extracted skills, dates, and sections</div>
                </div>
              </div>
            </div>
          </Card>
        </div>
      </section>
    </div>
  );
}
