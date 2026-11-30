import React, { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  Activity,
  Bell,
  Building2,
  FileSearch,
  GitCompare,
  LayoutDashboard,
  LogOut,
  Menu,
  Radar,
  Search,
  Settings,
  ShieldCheck,
  X,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/discover', label: 'Tender Discovery', icon: Search },
  { to: '/analyzer', label: 'Document Analyzer', icon: FileSearch },
  { to: '/vendors', label: 'Vendor Intelligence', icon: Building2 },
  { to: '/compliance', label: 'Compliance Checker', icon: ShieldCheck },
  { to: '/compare', label: 'Tender Comparison', icon: GitCompare },
  { to: '/monitoring', label: 'Monitoring & Alerts', icon: Bell },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export const AppShell: React.FC<{
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
  children: React.ReactNode;
}> = ({ title, subtitle, actions, children }) => {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const SidebarContent = (
    <div className="flex h-full flex-col bg-[#0B132B] text-slate-200">
      <div className="flex items-center gap-3 border-b border-slate-800/80 px-5 py-4">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-600 text-white shadow-sm shadow-blue-500/30">
          <Radar className="h-5 w-5" />
        </div>
        <div>
          <div className="text-sm font-bold tracking-tight text-white">TenderLens</div>
          <div className="text-[11px] font-medium text-blue-300/90">TinyFish Web Agent AI</div>
        </div>
      </div>

      <nav className="flex-1 space-y-1 px-3 py-4 overflow-y-auto">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'text-slate-300 hover:bg-slate-800/70 hover:text-white'
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      <div className="border-t border-slate-800/80 p-4 space-y-3">
        <div className="rounded-lg bg-slate-900/90 border border-slate-800 px-3 py-2.5">
          <div className="flex items-center gap-2 text-xs font-medium text-emerald-400">
            <Activity className="h-3.5 w-3.5" />
            <span>TinyFish Engine Ready</span>
          </div>
          <p className="mt-1 text-[11px] text-slate-400">
            Human approval required before any bid action.
          </p>
        </div>

        {user ? (
          <div className="flex items-center justify-between gap-2 pt-1">
            <div className="min-w-0">
              <div className="truncate text-xs font-semibold text-white">{user.name}</div>
              <div className="truncate text-[11px] text-slate-400">{user.organization}</div>
            </div>
            <button
              onClick={() => {
                logout();
                navigate('/auth');
              }}
              className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
              title="Sign out"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        ) : (
          <button
            onClick={() => navigate('/auth')}
            className="w-full rounded-lg border border-slate-700 bg-slate-800/70 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800"
          >
            Sign In / Workspace
          </button>
        )}
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 border-r border-slate-800">{SidebarContent}</aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-slate-950/60" onClick={() => setMobileOpen(false)} />
          <div className="relative z-10 w-64 h-full">{SidebarContent}</div>
          <button
            onClick={() => setMobileOpen(false)}
            className="relative z-10 m-3 h-9 w-9 rounded-full bg-white/10 text-white flex items-center justify-center"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur px-4 sm:px-8 py-4">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <button
                onClick={() => setMobileOpen(true)}
                className="lg:hidden rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-100"
              >
                <Menu className="h-5 w-5" />
              </button>
              <div>
                <h1 className="text-lg sm:text-xl font-bold tracking-tight text-slate-900">{title}</h1>
                {subtitle && <p className="text-xs sm:text-sm text-slate-500">{subtitle}</p>}
              </div>
            </div>
            {actions && <div className="flex items-center gap-2.5">{actions}</div>}
          </div>
        </header>

        <main className="flex-1 px-4 sm:px-8 py-6 max-w-[1440px] w-full mx-auto">{children}</main>
      </div>
    </div>
  );
};
