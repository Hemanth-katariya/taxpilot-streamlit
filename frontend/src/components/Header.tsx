import { useEffect, useState } from "react";
import { ShieldCheck, MessageSquare, Scale, Activity } from "lucide-react";
import { checkHealth } from "../services/api";

interface HeaderProps {
  activeTab: "chat" | "verify";
  setActiveTab: (tab: "chat" | "verify") => void;
}

export const Header: React.FC<HeaderProps> = ({ activeTab, setActiveTab }) => {
  const [healthStatus, setHealthStatus] = useState<"healthy" | "error" | "loading">("loading");

  useEffect(() => {
    checkHealth()
      .then((res) => {
        if (res.status === "healthy") setHealthStatus("healthy");
        else setHealthStatus("error");
      })
      .catch(() => setHealthStatus("error"));
  }, []);

  return (
    <header className="sticky top-0 z-50 w-full border-b border-slate-800 bg-slate-950/80 backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
        {/* Brand & Title */}
        <div className="flex items-center space-x-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-tr from-purple-600 to-indigo-500 shadow-lg shadow-purple-500/20">
            <ShieldCheck className="h-6 w-6 text-white" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h1 className="text-lg font-bold tracking-tight text-white">TaxPilot AI</h1>
              <span className="rounded-full bg-purple-500/10 px-2 py-0.5 text-[10px] font-medium text-purple-400 border border-purple-500/20">
                Phase 2 Agentic RAG
              </span>
            </div>
            <p className="text-xs text-slate-400">Indian GST Law Consultation & Statute Verification</p>
          </div>
        </div>

        {/* View Switcher Tabs */}
        <div className="flex items-center space-x-2 rounded-xl bg-slate-900/90 p-1.5 border border-slate-800">
          <button
            onClick={() => setActiveTab("chat")}
            className={`flex items-center space-x-2 rounded-lg px-4 py-2 text-xs font-semibold transition-all ${
              activeTab === "chat"
                ? "bg-purple-600 text-white shadow-md shadow-purple-600/30"
                : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/50"
            }`}
          >
            <MessageSquare className="h-4 w-4" />
            <span>Consultation Q&A</span>
          </button>

          <button
            onClick={() => setActiveTab("verify")}
            className={`flex items-center space-x-2 rounded-lg px-4 py-2 text-xs font-semibold transition-all ${
              activeTab === "verify"
                ? "bg-purple-600 text-white shadow-md shadow-purple-600/30"
                : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/50"
            }`}
          >
            <Scale className="h-4 w-4" />
            <span>Statute Verification Mode</span>
          </button>
        </div>

        {/* Health Check Badge */}
        <div className="flex items-center space-x-2 text-xs font-medium">
          <Activity className="h-3.5 w-3.5 text-slate-400" />
          <span className="text-slate-400">API Status:</span>
          {healthStatus === "loading" && (
            <span className="inline-flex items-center space-x-1 text-amber-400">
              <span className="h-2 w-2 animate-pulse rounded-full bg-amber-400"></span>
              <span>Checking...</span>
            </span>
          )}
          {healthStatus === "healthy" && (
            <span className="inline-flex items-center space-x-1 text-emerald-400">
              <span className="h-2 w-2 rounded-full bg-emerald-400 animate-ping"></span>
              <span className="h-2 w-2 rounded-full bg-emerald-400"></span>
              <span>Online (8000)</span>
            </span>
          )}
          {healthStatus === "error" && (
            <span className="inline-flex items-center space-x-1 text-rose-400">
              <span className="h-2 w-2 rounded-full bg-rose-500"></span>
              <span>Offline</span>
            </span>
          )}
        </div>
      </div>
    </header>
  );
};
