import React from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  Bot,
  Building2,
  FileSearch,
  GitCompare,
  Radar,
  ShieldCheck,
  Sparkles,
  TrendingUp,
} from 'lucide-react';

const MODULES = [
  {
    icon: Bot,
    title: 'Autonomous Tender Discovery',
    desc: 'TinyFish web agents navigate CPPP, GeM, and state tender portals to extract and deduplicate live opportunities.',
  },
  {
    icon: FileSearch,
    title: 'AI Tender Document Analyzer',
    desc: 'Extract EMD, turnover thresholds, certifications, and Critical Requirements with exact PDF page references.',
  },
  {
    icon: Building2,
    title: 'Vendor Intelligence Agent',
    desc: 'Research public websites and directories with strict distinction between verified, reported, and unverified claims.',
  },
  {
    icon: ShieldCheck,
    title: 'Intelligent Compliance Checker',
    desc: 'Generate requirement-by-requirement matrices distinguishing Compliant, Needs Review, Missing Evidence, and Non-Compliant.',
  },
  {
    icon: TrendingUp,
    title: 'Explainable Opportunity Scoring',
    desc: 'Transparent 0–100 scoring across eligibility, budget, geography, technical capability, and deadline feasibility.',
  },
  {
    icon: GitCompare,
    title: 'Tender Comparison & Monitoring',
    desc: 'Side-by-side multi-tender comparison reports plus deadline alerts and live portal re-checks.',
  },
];

export const LandingPage: React.FC = () => {
  return (
    <div className="min-h-screen bg-[#0B132B] text-white">
      {/* Navbar */}
      <header className="border-b border-slate-800/80 bg-[#0B132B]/90 backdrop-blur sticky top-0 z-30">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-600 shadow-lg shadow-blue-600/30">
              <Radar className="h-5 w-5 text-white" />
            </div>
            <div>
              <span className="text-lg font-bold tracking-tight">TenderLens</span>
              <span className="ml-2 rounded-full border border-blue-500/30 bg-blue-500/10 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-blue-300">
                Powered by TinyFish
              </span>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Link
              to="/auth"
              className="rounded-lg px-4 py-2 text-sm font-medium text-slate-300 hover:text-white"
            >
              Sign In
            </Link>
            <Link
              to="/dashboard"
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500 transition-colors"
            >
              Launch Platform <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="mx-auto max-w-7xl px-6 pt-20 pb-16">
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="max-w-3xl"
        >
          <div className="inline-flex items-center gap-2 rounded-full border border-blue-500/30 bg-blue-500/10 px-3.5 py-1 text-xs font-medium text-blue-300 mb-6">
            <Sparkles className="h-3.5 w-3.5" />
            From Tender Discovery to Intelligent Procurement Decisions
          </div>
          <h1 className="text-4xl sm:text-5xl font-bold tracking-tight text-white leading-[1.12]">
            Autonomous Procurement Intelligence Powered by Real Web Agents.
          </h1>
          <p className="mt-5 text-lg text-slate-300 leading-relaxed">
            TenderLens deploys live TinyFish browser agents to discover public tenders, analyze dense RFP PDFs with
            page-level citations, verify vendor evidence, and compute explainable bid compliance.
          </p>
          <div className="mt-8 flex flex-wrap gap-4">
            <Link
              to="/discover"
              className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-6 py-3 text-sm font-semibold text-white shadow-lg shadow-blue-600/25 hover:bg-blue-500"
            >
              Run Live Tender Discovery <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/dashboard"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900/70 px-6 py-3 text-sm font-semibold text-slate-200 hover:bg-slate-800"
            >
              Open Executive Dashboard
            </Link>
          </div>
        </motion.div>

        {/* Architecture Grid */}
        <div className="mt-16 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {MODULES.map((m) => {
            const Icon = m.icon;
            return (
              <div
                key={m.title}
                className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 hover:border-blue-500/40 transition-colors"
              >
                <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600/20 text-blue-400">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="text-base font-semibold text-white">{m.title}</h3>
                <p className="mt-2 text-sm text-slate-400 leading-relaxed">{m.desc}</p>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
};
