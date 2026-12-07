import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Kanban,
  Mail,
  Moon,
  RotateCcw,
  Shield,
  Sun,
  UserCheck,
  Users,
} from "lucide-react";
import { api, rotateSessionId } from "./api";
import { FounderDrawer } from "./components/FounderDrawer";
import { Step1Profile } from "./components/Step1Profile";
import { Step2People } from "./components/Step2People";
import { Step3Emails } from "./components/Step3Emails";
import { Step4Tracker } from "./components/Step4Tracker";
import type { HealthInfo, MatchedFounder, UserProfile } from "./types";

type StepId = 1 | 2 | 3 | 4;

const STEPS: Array<{ id: StepId; label: string; icon: React.ReactNode }> = [
  { id: 1, label: "Profile", icon: <UserCheck className="h-4 w-4" /> },
  { id: 2, label: "People", icon: <Users className="h-4 w-4" /> },
  { id: 3, label: "Emails", icon: <Mail className="h-4 w-4" /> },
  { id: 4, label: "Track", icon: <Kanban className="h-4 w-4" /> },
];

export function App() {
  const [step, setStep] = useState<StepId>(1);
  const [dark, setDark] = useState<boolean>(() => localStorage.getItem("fp_theme") === "dark");
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [selectedFounderIds, setSelectedFounderIds] = useState<string[]>([]);
  const [activeFounder, setActiveFounder] = useState<MatchedFounder | null>(null);
  const [toast, setToast] = useState<{ msg: string; type: "ok" | "err" } | null>(null);

  const toastTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.setItem("fp_theme", dark ? "dark" : "light");
  }, [dark]);

  useEffect(() => {
    return () => {
      if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    };
  }, []);

  const notify = useCallback((msg: string, type: "ok" | "err" = "ok") => {
    setToast({ msg, type });
    if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    toastTimerRef.current = setTimeout(() => {
      setToast((curr) => (curr?.msg === msg ? null : curr));
    }, 4200);
  }, []);

  useEffect(() => {
    api.health().then(setHealth).catch(() => {});
    api.getProfile().then(setProfile).catch((err: unknown) => {
      if (err instanceof Error && err.message.includes("Web Crypto")) {
        notify(err.message, "err");
      }
    });
  }, [notify]);

  const toggleFounder = (id: string) => {
    setSelectedFounderIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  const handleReset = async () => {
    try {
      await api.clearSession();
      rotateSessionId();
      setProfile(null);
      setSelectedFounderIds([]);
      setActiveFounder(null);
      setStep(1);
      notify("Session data cleared.");
    } catch {
      notify("Failed to clear session", "err");
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/90 backdrop-blur-md dark:border-slate-800 dark:bg-slate-950/90">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-600 to-emerald-500 font-black text-white shadow-sm">
              FP
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-base font-extrabold tracking-tight text-slate-900 dark:text-white">
                  FoundrPing
                </span>
                <span className="rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300">
                  India Startups
                </span>
              </div>
              <p className="text-[11px] text-slate-500">
                {health
                  ? `${health.startups_verified} verified startups • ${health.founders_verified} founders • Zero paid APIs`
                  : "Grounded founder outreach for SWE students"}
              </p>
            </div>
          </div>

          {/* 4-Step Progress Flow */}
          <nav aria-label="Outreach workflow" className="flex items-center gap-1 rounded-xl bg-slate-100 p-1 dark:bg-slate-900">
            {STEPS.map((s) => {
              const active = step === s.id;
              return (
                <button
                  key={s.id}
                  type="button"
                  aria-current={active ? "step" : undefined}
                  onClick={() => setStep(s.id)}
                  className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                    active
                      ? "bg-white text-indigo-600 shadow-xs dark:bg-slate-800 dark:text-indigo-400"
                      : "text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
                  }`}
                >
                  {s.icon}
                  <span>
                    {s.id}. {s.label}
                  </span>
                  {s.id === 2 && selectedFounderIds.length > 0 && (
                    <span className="rounded-full bg-indigo-100 px-1.5 text-[10px] text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
                      {selectedFounderIds.length}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>

          {/* Actions */}
          <div className="flex items-center gap-2">
            <span
              title="Real founder sending is permanently disabled"
              className="hidden items-center gap-1 rounded-lg bg-slate-100 px-2.5 py-1.5 text-[11px] font-semibold text-slate-600 dark:bg-slate-900 dark:text-slate-300 lg:inline-flex"
            >
              <Shield className="h-3.5 w-3.5 text-emerald-500" /> Safe-Send Mode
            </span>
            <button
              type="button"
              onClick={handleReset}
              title="Clear session profile & tracker"
              className="rounded-lg border border-slate-200 p-2 text-slate-500 hover:bg-slate-100 dark:border-slate-800 dark:hover:bg-slate-900"
            >
              <RotateCcw className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={() => setDark(!dark)}
              aria-label="Toggle theme"
              className="rounded-lg border border-slate-200 p-2 text-slate-500 hover:bg-slate-100 dark:border-slate-800 dark:hover:bg-slate-900"
            >
              {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto max-w-6xl px-4 py-6">
        {step === 1 && (
          <Step1Profile
            profile={profile}
            onConfirmed={(saved) => {
              setProfile(saved);
              setStep(2);
            }}
            notify={notify}
          />
        )}
        {step === 2 && (
          <Step2People
            hasProfile={Boolean(profile)}
            selectedFounderIds={selectedFounderIds}
            onToggleSelect={toggleFounder}
            onSelectBatch={setSelectedFounderIds}
            onOpenFounder={setActiveFounder}
            onProceedToEmails={() => setStep(3)}
            notify={notify}
          />
        )}
        {step === 3 && (
          <Step3Emails
            selectedFounderIds={selectedFounderIds}
            health={health}
            onGoTracker={() => setStep(4)}
            notify={notify}
          />
        )}
        {step === 4 && <Step4Tracker notify={notify} />}
      </main>

      {/* Founder Profile Drawer */}
      <FounderDrawer
        item={activeFounder}
        onClose={() => setActiveFounder(null)}
        onSelectAndDraft={(fid) => {
          setSelectedFounderIds((prev) => (prev.includes(fid) ? prev : [...prev, fid]));
          setStep(3);
        }}
        notify={notify}
      />

      {/* Footer Note */}
      <footer className="mx-auto max-w-6xl px-4 py-6 text-center text-xs text-slate-500">
        {health?.storage_note ||
          "Zero paid APIs • Real founder sending disabled • Curated from public sources with citations."}
      </footer>

      {/* Toast Notification */}
      {toast && (
        <div
          role="status"
          className={`fixed bottom-5 right-5 z-50 rounded-xl px-4 py-3 text-xs font-semibold text-white shadow-lg ${
            toast.type === "err" ? "bg-rose-600" : "bg-slate-900 dark:bg-indigo-600"
          }`}
        >
          {toast.msg}
        </div>
      )}
    </div>
  );
}

export default App;
