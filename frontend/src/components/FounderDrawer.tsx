import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  BadgeCheck,
  CheckSquare,
  ExternalLink,
  Mail,
  RefreshCw,
  Sparkles,
  X,
} from "lucide-react";
import { api } from "../api";
import type { EmailFinderReport, MatchedFounder } from "../types";

interface Props {
  item: MatchedFounder | null;
  onClose: () => void;
  onSelectAndDraft: (founderId: string) => void;
  notify: (msg: string, type?: "ok" | "err") => void;
}

const CONFIDENCE_BADGES: Record<string, string> = {
  "verified-public": "bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-200",
  "pattern+MX-ok": "bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-200",
  unverified: "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300",
};

const REFERRAL_CHECKS = [
  "Read the startup's website / product docs so you don't ask basic questions",
  "Check if they have public GitHub repos — consider opening a small issue/PR first",
  "Prepare a 1-sentence link between your best project and their tech stack",
  "Confirm domain MX status below before opening your mail client",
];

function isSafeHttpUrl(url: string | null | undefined): url is string {
  return Boolean(url && /^https?:\/\//i.test(url.trim()));
}

export const FounderDrawer: React.FC<Props> = ({ item, onClose, onSelectAndDraft, notify }) => {
  const [finderReport, setFinderReport] = useState<EmailFinderReport | null>(null);
  const [checkingEmail, setCheckingEmail] = useState(false);
  const [checkedSteps, setCheckedSteps] = useState<Record<number, boolean>>({});

  useEffect(() => {
    setFinderReport(null);
    setCheckedSteps({});
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [item?.founder.id]);

  if (!item) return null;
  const { founder, score_breakdown: sb, common_ground, warm_path_hints } = item;
  const s = founder.startup;

  const runLiveCheck = async () => {
    setCheckingEmail(true);
    try {
      const rep = await api.checkEmailFinder(founder.id, founder.name, s.website);
      setFinderReport(rep);
      notify(`Checked MX & public pages for ${rep.domain}: ${rep.best_confidence}`);
    } catch (err: any) {
      notify(err.message || "Email check failed", "err");
    } finally {
      setCheckingEmail(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={`Founder profile for ${founder.name}`}
      className="fixed inset-0 z-50 flex justify-end bg-slate-950/50 backdrop-blur-xs"
    >
      <div className="relative h-full w-full max-w-2xl overflow-y-auto bg-white p-6 shadow-2xl dark:bg-slate-900">
        <button
          type="button"
          onClick={onClose}
          className="absolute right-5 top-5 rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800"
          aria-label="Close profile drawer"
        >
          <X className="h-5 w-5" />
        </button>

        {/* Header */}
        <div className="pr-10">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-2xl font-bold text-slate-900 dark:text-white">{founder.name}</h2>
            {founder.verified && s.verified ? (
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300">
                <BadgeCheck className="h-3.5 w-3.5" /> Verified Record
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-700 dark:bg-amber-950/60 dark:text-amber-300">
                <AlertTriangle className="h-3.5 w-3.5" /> Needs Manual Verification
              </span>
            )}
          </div>
          <p className="mt-1 text-sm font-medium text-slate-600 dark:text-slate-300">
            {founder.role} at <strong>{s.name}</strong> • {s.sector} • {s.city} • {s.stage}
          </p>
        </div>

        {/* Common Ground & Warm Path */}
        {(common_ground.length > 0 || warm_path_hints.length > 0) && (
          <div className="mt-5 rounded-xl border border-emerald-200 bg-emerald-50/60 p-4 dark:border-emerald-900/60 dark:bg-emerald-950/30">
            <h3 className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-emerald-800 dark:text-emerald-300">
              <Sparkles className="h-3.5 w-3.5" /> Common Ground & Warm Path Highlights
            </h3>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {common_ground.map((cg, i) => (
                <span key={i} className="rounded-md bg-white px-2.5 py-1 text-xs font-medium text-emerald-900 shadow-xs dark:bg-slate-900 dark:text-emerald-200">
                  {cg}
                </span>
              ))}
              {warm_path_hints.map((wp, i) => (
                <span key={`w-${i}`} className="rounded-md bg-amber-100 px-2.5 py-1 text-xs font-semibold text-amber-900 dark:bg-amber-950 dark:text-amber-200">
                  {wp}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Founder Bio & Background */}
        <div className="mt-5 space-y-4">
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wide text-slate-500">Founder Background</h3>
            <ul className="mt-1.5 space-y-1 text-sm text-slate-700 dark:text-slate-300">
              {founder.bio_facts.map((fact, idx) => (
                <li key={idx}>• {fact}</li>
              ))}
            </ul>
            <div className="mt-2.5 grid gap-2 text-xs text-slate-600 dark:text-slate-400 sm:grid-cols-2">
              <div className="rounded-lg bg-slate-50 p-2.5 dark:bg-slate-800/60">
                <strong>Education:</strong>{" "}
                {founder.education.length ? (
                  founder.education.join(", ")
                ) : (
                  <span className="italic text-slate-400">Not found on public pages</span>
                )}
              </div>
              <div className="rounded-lg bg-slate-50 p-2.5 dark:bg-slate-800/60">
                <strong>Past Companies:</strong>{" "}
                {founder.past_companies.length ? (
                  founder.past_companies.join(", ")
                ) : (
                  <span className="italic text-slate-400">Not found on public pages</span>
                )}
              </div>
            </div>
          </div>

          {/* Startup Summary & Fit Rationale */}
          <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">{s.name}</h3>
              <div className="flex gap-3 text-xs">
                {isSafeHttpUrl(s.website) && (
                  <a
                    href={s.website}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                  >
                    Website <ExternalLink className="h-3 w-3" />
                  </a>
                )}
                {isSafeHttpUrl(s.hiring_url) && (
                  <a
                    href={s.hiring_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 font-medium text-emerald-600 hover:underline dark:text-emerald-400"
                  >
                    Careers <ExternalLink className="h-3 w-3" />
                  </a>
                )}
              </div>
            </div>
            <p className="mt-1.5 text-sm text-slate-700 dark:text-slate-300">{s.one_liner}</p>
            <p className="mt-2 rounded-lg bg-indigo-50/70 p-2.5 text-xs text-indigo-900 dark:bg-indigo-950/40 dark:text-indigo-200">
              <strong>Why SWE students target {s.name}:</strong> {s.fit_rationale}
            </p>
            <div className="mt-3 flex flex-wrap gap-1.5">
              {s.stack_tags.map((t) => (
                <span key={t} className="rounded-md bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                  {t}
                </span>
              ))}
            </div>
            {s.quality_signals.traction_signal && (
              <p className="mt-2 text-xs text-slate-500">
                <strong>Traction:</strong> {s.quality_signals.traction_signal}
              </p>
            )}
          </div>

          {/* Email Finder & Honest Confidence */}
          <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-xs font-bold uppercase tracking-wide text-slate-500">
                  Email Candidates & Honest Verification
                </h3>
                <p className="text-[11px] text-slate-500">
                  Pattern guesses are never claimed as confirmed. Run live DNS MX + public-page check below.
                </p>
              </div>
              <button
                type="button"
                onClick={runLiveCheck}
                disabled={checkingEmail}
                className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-100 disabled:opacity-50 dark:border-indigo-900 dark:bg-indigo-950/60 dark:text-indigo-200"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${checkingEmail ? "animate-spin" : ""}`} />
                {checkingEmail ? "Checking MX..." : "Run Live MX Check"}
              </button>
            </div>

            {finderReport && (
              <div className="mt-3 rounded-lg bg-slate-50 p-2.5 text-xs text-slate-700 dark:bg-slate-950 dark:text-slate-300">
                <div>
                  <strong>Domain:</strong> <code>{finderReport.domain}</code> • <strong>MX OK:</strong>{" "}
                  {finderReport.mx_ok ? `Yes (${finderReport.mx_provider})` : "No"} •{" "}
                  <strong>Catch-all note:</strong> {finderReport.catch_all_status}
                </div>
                {finderReport.public_emails_found.length > 0 && (
                  <div className="mt-1">
                    <strong>Public site emails found:</strong> {finderReport.public_emails_found.join(", ")}
                  </div>
                )}
              </div>
            )}

            <div className="mt-3 space-y-1.5">
              {(finderReport ? finderReport.candidates : founder.email_candidates).slice(0, 4).map((cand) => (
                <div
                  key={cand.email}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-slate-50 px-3 py-2 text-xs dark:bg-slate-950"
                >
                  <code className="font-semibold text-slate-800 dark:text-slate-200">{cand.email}</code>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                      CONFIDENCE_BADGES[cand.confidence] || CONFIDENCE_BADGES.unverified
                    }`}
                  >
                    {cand.confidence}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Referral Readiness Checklist (Beyond the Product) */}
          <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
            <h3 className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-slate-500">
              <CheckSquare className="h-3.5 w-3.5 text-indigo-500" /> Outreach & Referral Readiness Checklist
            </h3>
            <div className="mt-2 space-y-2">
              {REFERRAL_CHECKS.map((txt, idx) => (
                <label key={idx} className="flex items-start gap-2 text-xs text-slate-700 dark:text-slate-300">
                  <input
                    type="checkbox"
                    checked={Boolean(checkedSteps[idx])}
                    onChange={(e) => setCheckedSteps({ ...checkedSteps, [idx]: e.target.checked })}
                    className="mt-0.5 rounded border-slate-300"
                  />
                  <span className={checkedSteps[idx] ? "line-through text-slate-400" : ""}>{txt}</span>
                </label>
              ))}
            </div>
          </div>

          {/* Source Citations */}
          <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
            <h3 className="text-xs font-bold uppercase tracking-wide text-slate-500">
              Source Citations (Last verified: {s.last_verified_at || "Unverified"})
            </h3>
            <div className="mt-2 space-y-2 text-xs">
              <div>
                <span className="font-semibold text-slate-700 dark:text-slate-300">Founder evidence URLs:</span>
                <ul className="mt-1 space-y-1">
                  {founder.source_urls.filter(isSafeHttpUrl).map((url) => (
                    <li key={`f-${url}`}>
                      <a
                        href={url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 break-all text-indigo-600 hover:underline dark:text-indigo-400"
                      >
                        {url} <ExternalLink className="h-3 w-3 shrink-0" />
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
              <div>
                <span className="font-semibold text-slate-700 dark:text-slate-300">Startup sources:</span>
                <ul className="mt-1 space-y-1">
                  {s.source_urls.filter(isSafeHttpUrl).map((url) => (
                    <li key={`s-${url}`}>
                      <a
                        href={url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 break-all text-slate-600 hover:text-indigo-600 hover:underline dark:text-slate-400"
                      >
                        {url} <ExternalLink className="h-3 w-3 shrink-0" />
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        </div>

        <div className="mt-6 flex justify-end gap-3 border-t border-slate-200 pt-4 dark:border-slate-800">
          <button
            type="button"
            onClick={onClose}
            className="rounded-xl border border-slate-200 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200"
          >
            Close
          </button>
          <button
            type="button"
            onClick={() => {
              onSelectAndDraft(founder.id);
              onClose();
            }}
            className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-500"
          >
            <Mail className="h-4 w-4" /> Draft Grounded Email
          </button>
        </div>
      </div>
    </div>
  );
};
