import { useState } from "react";
import {
  Scale,
  Search,
  CheckCircle2,
  XCircle,
  AlertCircle,
  FileText,
  History,
  ShieldAlert,
  ArrowRight
} from "lucide-react";
import type { StatuteVerifyResponse } from "../types";
import { verifyStatute } from "../services/api";

export const StatuteVerificationView: React.FC = () => {
  const [queryInput, setQueryInput] = useState("");
  const [claimInput, setClaimInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [result, setResult] = useState<StatuteVerifyResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Pre-filled sample verification claims for one-click testing
  const sampleVerifications = [
    {
      label: "Verify Section 16(4) ITC Claim Cutoff",
      query: "Verify claim: consultant says Section 16(4) allows ITC claim till December of the following year",
      claim: "consultant says Section 16(4) allows ITC claim till December of the following year"
    },
    {
      label: "Verify Section 47 Uncapped Late Fee Claim",
      query: "Verify claim: Section 47 imposes an uncapped late fee of Rs 100 per day without turnover limit",
      claim: "Section 47 imposes an uncapped late fee of Rs 100 per day without turnover limit"
    },
    {
      label: "Verify Section 50(1) Simple Interest Rate",
      query: "Verify claim: simple interest under Section 50(1) on delayed payment is 18% per annum",
      claim: "simple interest under Section 50(1) on delayed payment is 18% per annum"
    }
  ];

  const handleVerify = async (queryOverride?: string, claimOverride?: string) => {
    const q = queryOverride || queryInput;
    const c = claimOverride || claimInput;
    if (!q.trim() && !c.trim()) return;

    setIsLoading(true);
    setError(null);
    try {
      const res = await verifyStatute(q || `Verify Section: ${c}`, c || undefined);
      setResult(res);
    } catch (err: any) {
      setError(err.message || "Failed to execute statute verification.");
    } finally {
      setIsLoading(false);
    }
  };

  const getStatusColor = (status: string) => {
    const s = status.toLowerCase();
    if (s === "in_force") return "bg-emerald-500/15 text-emerald-400 border-emerald-500/30";
    if (s === "superseded") return "bg-rose-500/15 text-rose-400 border-rose-500/30";
    return "bg-amber-500/15 text-amber-400 border-amber-500/30";
  };

  const getVerdictBanner = (verdict: "true" | "false" | "partially_true") => {
    if (verdict === "true") {
      return (
        <div className="flex items-center space-x-3 rounded-2xl border-2 border-emerald-500 bg-emerald-950/40 p-5 shadow-lg shadow-emerald-500/10">
          <CheckCircle2 className="h-8 w-8 shrink-0 text-emerald-400" />
          <div>
            <div className="text-sm font-bold uppercase tracking-wider text-emerald-300">
              VERDICT: TRUE (ACCURATE CLAIM)
            </div>
            <p className="mt-1 text-xs text-emerald-100/90 leading-relaxed">
              The verified claim aligns with the governing active statutory text currently in force.
            </p>
          </div>
        </div>
      );
    }
    if (verdict === "false") {
      return (
        <div className="flex items-center space-x-3 rounded-2xl border-2 border-rose-500 bg-rose-950/40 p-5 shadow-lg shadow-rose-500/10">
          <XCircle className="h-8 w-8 shrink-0 text-rose-400" />
          <div>
            <div className="text-sm font-bold uppercase tracking-wider text-rose-300">
              VERDICT: FALSE (STATUTORY MISMATCH / SUPERSEDED)
            </div>
            <p className="mt-1 text-xs text-rose-100/90 leading-relaxed">
              The consultant claim conflicts with the active statutory provisions or relies on superseded/stale law.
            </p>
          </div>
        </div>
      );
    }
    return (
      <div className="flex items-center space-x-3 rounded-2xl border-2 border-amber-500 bg-amber-950/40 p-5 shadow-lg shadow-amber-500/10">
        <AlertCircle className="h-8 w-8 shrink-0 text-amber-400" />
        <div>
          <div className="text-sm font-bold uppercase tracking-wider text-amber-300">
            VERDICT: PARTIALLY TRUE / CONDITIONAL
          </div>
          <p className="mt-1 text-xs text-amber-100/90 leading-relaxed">
            The claim holds partially true but requires specific statutory conditions, provisos, or turnover limits to apply.
          </p>
        </div>
      </div>
    );
  };

  return (
    <div className="flex h-[calc(100vh-73px)] w-full overflow-y-auto bg-slate-950 p-6">
      <div className="mx-auto max-w-5xl space-y-8 pb-12 w-full">
        {/* Header Title */}
        <div className="space-y-2">
          <div className="flex items-center space-x-2">
            <Scale className="h-6 w-6 text-purple-400" />
            <h2 className="text-xl font-bold text-white">Statute Verification Mode (Node 3)</h2>
          </div>
          <p className="text-xs text-slate-400">
            Dedicated audit mode that bypasses generic RAG synthesis to directly retrieve tip provisions, trace statutory amendments (`superseded_by`), and verify legal consultant claims against active Indian GST law.
          </p>
        </div>

        {/* Quick Sample Buttons */}
        <div className="space-y-2">
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            One-Click Benchmark Claims:
          </label>
          <div className="flex flex-wrap gap-2">
            {sampleVerifications.map((s, idx) => (
              <button
                key={idx}
                onClick={() => {
                  setQueryInput(s.query);
                  setClaimInput(s.claim);
                  handleVerify(s.query, s.claim);
                }}
                className="flex items-center space-x-1.5 rounded-xl border border-slate-800 bg-slate-900 px-3.5 py-2 text-xs font-medium text-slate-300 transition hover:border-purple-500/50 hover:bg-slate-800 hover:text-white"
              >
                <span>{s.label}</span>
                <ArrowRight className="h-3 w-3 text-purple-400" />
              </button>
            ))}
          </div>
        </div>

        {/* Input Form Card */}
        <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl space-y-4">
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-slate-300">
              Section Number or Full Query to Verify:
            </label>
            <input
              type="text"
              value={queryInput}
              onChange={(e) => setQueryInput(e.target.value)}
              placeholder="e.g. Section 16(4) of CGST Act OR Verify claim regarding ITC cutoff deadline"
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:border-purple-500 focus:outline-none focus:ring-1 focus:ring-purple-500"
            />
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-slate-300">
              Specific Legal Claim to Check against Statutory Tip (Optional):
            </label>
            <textarea
              value={claimInput}
              onChange={(e) => setClaimInput(e.target.value)}
              placeholder="e.g. Consultant says Section 16(4) allows input tax credit claim till December of the following year."
              rows={2}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:border-purple-500 focus:outline-none focus:ring-1 focus:ring-purple-500"
            />
          </div>

          <button
            onClick={() => handleVerify()}
            disabled={isLoading || (!queryInput.trim() && !claimInput.trim())}
            className="flex w-full items-center justify-center space-x-2 rounded-xl bg-gradient-to-r from-purple-600 to-indigo-600 py-3 text-sm font-semibold text-white shadow-lg shadow-purple-600/30 transition hover:from-purple-500 hover:to-indigo-500 disabled:opacity-50"
          >
            {isLoading ? (
              <>
                <div className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent"></div>
                <span>Inspecting Active Database & Tracing Amendment Chain...</span>
              </>
            ) : (
              <>
                <Search className="h-4 w-4" />
                <span>Execute Statute Audit & Verification</span>
              </>
            )}
          </button>
        </div>

        {/* Error State */}
        {error && (
          <div className="flex items-center space-x-3 rounded-2xl border border-rose-500/40 bg-rose-950/30 p-4 text-xs text-rose-300">
            <ShieldAlert className="h-5 w-5 shrink-0 text-rose-400" />
            <span>{error}</span>
          </div>
        )}

        {/* Output Results Panel */}
        {result && (
          <div className="space-y-6 animate-fadeIn">
            {/* Verdict Banner */}
            {result.verification_result.claim_checked &&
              getVerdictBanner(result.verification_result.verification_status)}

            {/* Grounded Explanation Box */}
            <div className="rounded-2xl border border-slate-800 bg-slate-900/90 p-6 shadow-xl space-y-3">
              <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                <div className="flex items-center space-x-2">
                  <FileText className="h-5 w-5 text-purple-400" />
                  <h3 className="text-sm font-bold text-white">
                    Verified Statutory Analysis ({result.verification_result.section_number})
                  </h3>
                </div>
                <div className="flex items-center space-x-2">
                  {/* Status Badge */}
                  {result.citations && result.citations.length > 0 && (
                    <span
                      className={`rounded-lg border px-3 py-1 text-xs font-bold uppercase ${getStatusColor(
                        result.citations[0].status
                      )}`}
                    >
                      STATUS: {result.citations[0].status}
                    </span>
                  )}
                </div>
              </div>

              <p className="text-sm leading-relaxed text-slate-200 font-normal whitespace-pre-wrap">
                {result.verification_result.explanation}
              </p>
            </div>

            {/* Current Governing Text & Citations */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {/* Active Text Box */}
              <div className="rounded-2xl border border-slate-800 bg-slate-900/90 p-6 shadow-xl space-y-3">
                <div className="flex items-center space-x-2 text-xs font-bold uppercase tracking-wider text-purple-400 border-b border-slate-800 pb-3">
                  <FileText className="h-4 w-4" />
                  <span>Current Active Statutory Text (In Force)</span>
                </div>
                <div className="max-h-80 overflow-y-auto rounded-xl bg-slate-950 p-4 font-mono text-xs text-slate-300 leading-relaxed border border-slate-800/80">
                  {result.verification_result.current_governing_text || "No exact section text matched."}
                </div>
              </div>

              {/* Amendment History & Citations List */}
              <div className="rounded-2xl border border-slate-800 bg-slate-900/90 p-6 shadow-xl space-y-4">
                <div className="flex items-center space-x-2 text-xs font-bold uppercase tracking-wider text-amber-400 border-b border-slate-800 pb-3">
                  <History className="h-4 w-4" />
                  <span>Amendment History & Currency Flags</span>
                </div>

                {/* Amendment Status Notes */}
                {result.amendment_status_flags && result.amendment_status_flags.length > 0 ? (
                  <div className="space-y-3">
                    {result.amendment_status_flags.map((flag, idx) => (
                      <div
                        key={idx}
                        className="rounded-xl border border-amber-500/30 bg-amber-950/15 p-3.5 text-xs text-amber-200 space-y-1"
                      >
                        <div className="font-bold text-amber-300">
                          Superseded Reference Detected ({flag.chunk_id})
                        </div>
                        <p className="text-amber-200/90">{flag.note}</p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="rounded-xl bg-slate-950/50 p-4 text-xs text-slate-400 border border-slate-800/60">
                    No superseded or stale statutory references detected for this section. The retrieved text is currently active and in force.
                  </div>
                )}

                {/* Citations Summary */}
                {result.citations && result.citations.length > 0 && (
                  <div className="space-y-2 pt-2 border-t border-slate-800">
                    <div className="text-[11px] font-semibold text-slate-400 uppercase">
                      Surfaced Governing Provisions:
                    </div>
                    {result.citations.map((cit, idx) => (
                      <div
                        key={idx}
                        className="flex items-center justify-between rounded-lg bg-slate-950 px-3 py-2 text-xs border border-slate-800"
                      >
                        <span className="font-semibold text-white">{cit.section_number}</span>
                        <span className="text-slate-400 text-[11px] truncate max-w-[180px]">
                          {cit.title || cit.source_type}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
