import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ClipboardCopy,
  ExternalLink,
  FlaskConical,
  RefreshCw,
  Send,
  ShieldAlert,
} from "lucide-react";
import { api } from "../api";
import type { GeneratedEmail, HealthInfo } from "../types";

interface Props {
  selectedFounderIds: string[];
  health: HealthInfo | null;
  onGoTracker: () => void;
  notify: (msg: string, type?: "ok" | "err") => void;
}

function countWords(txt: string): number {
  return txt.trim() ? txt.trim().split(/\s+/).length : 0;
}

async function generateInBatches(
  founderIds: string[],
  tone: "friendly" | "formal" | "concise",
  useOllama: boolean
): Promise<GeneratedEmail[]> {
  const results: GeneratedEmail[] = [];
  for (let i = 0; i < founderIds.length; i += 20) {
    const batch = founderIds.slice(i, i + 20);
    const res = await api.generateEmails(batch, tone, useOllama);
    results.push(...res);
  }
  return results;
}

export const Step3Emails: React.FC<Props> = ({
  selectedFounderIds,
  health,
  onGoTracker,
  notify,
}) => {
  const [emails, setEmails] = useState<GeneratedEmail[]>([]);
  const [tone, setTone] = useState<"friendly" | "formal" | "concise">("friendly");
  const [useOllama, setUseOllama] = useState(false);
  const [loading, setLoading] = useState(false);
  const [savingId, setSavingId] = useState<string | null>(null);
  const [dirtyIds, setDirtyIds] = useState<Record<string, boolean>>({});

  useEffect(() => {
    let active = true;
    const init = async () => {
      setLoading(true);
      try {
        const existing = await api.listEmails();
        if (!active) return;
        if (selectedFounderIds.length > 0) {
          const existingByFounder = new Map(existing.map((e) => [e.founder_id, e]));
          const missingIds = selectedFounderIds.filter((id) => !existingByFounder.has(id));
          let combined = existing.filter((e) => selectedFounderIds.includes(e.founder_id));
          if (missingIds.length > 0) {
            const generated = await generateInBatches(missingIds, tone, useOllama);
            if (!active) return;
            const genMap = new Map(generated.map((e) => [e.founder_id, e]));
            combined = selectedFounderIds
              .map((id) => existingByFounder.get(id) || genMap.get(id))
              .filter((e): e is GeneratedEmail => Boolean(e));
          }
          setEmails(combined);
        } else {
          setEmails(existing);
        }
      } catch (e: any) {
        if (active) notify(e.message || "Could not generate emails", "err");
      } finally {
        if (active) setLoading(false);
      }
    };
    init();
    return () => {
      active = false;
    };
  }, [selectedFounderIds.join(",")]);

  const regenerateAll = async (nextTone: "friendly" | "formal" | "concise") => {
    setTone(nextTone);
    const ids = emails.map((e) => e.founder_id);
    if (!ids.length) return;
    setLoading(true);
    try {
      const res = await generateInBatches(ids, nextTone, useOllama);
      setEmails(res);
      setDirtyIds({});
      notify(`Regenerated ${res.length} grounded drafts (${nextTone} tone).`);
    } catch (e: any) {
      notify(e.message || "Regeneration failed", "err");
    } finally {
      setLoading(false);
    }
  };

  const regenerateOne = async (email: GeneratedEmail) => {
    setSavingId(email.id);
    try {
      const updated = await api.regenerateEmail(email.id, tone, useOllama);
      setEmails((prev) => prev.map((e) => (e.id === email.id ? updated : e)));
      setDirtyIds((prev) => ({ ...prev, [email.id]: false }));
      notify(`Regenerated draft for ${email.founder_name}.`);
    } catch (e: any) {
      notify(e.message || "Regeneration failed", "err");
    } finally {
      setSavingId(null);
    }
  };

  const saveEdit = async (email: GeneratedEmail, nextStatus?: GeneratedEmail["status"]) => {
    setSavingId(email.id);
    try {
      const updated = await api.updateEmail(email.id, email.subject, email.body, nextStatus || email.status);
      setEmails((prev) => prev.map((e) => (e.id === email.id ? updated : e)));
      setDirtyIds((prev) => ({ ...prev, [email.id]: false }));
      if (nextStatus === "Marked as sent") {
        await api.upsertOutreach({
          founder_id: email.founder_id,
          email_subject: updated.subject,
          email_body: updated.body,
          status: "Sent",
          notes: "Marked as sent via user's mail client",
        });
        notify(`Marked as sent & logged to Tracker (${email.founder_name}).`);
      } else {
        notify("Saved & re-checked grounding.");
      }
    } catch (e: any) {
      notify(e.message || "Failed to update email", "err");
    } finally {
      setSavingId(null);
    }
  };

  const handleTestSend = async (email: GeneratedEmail) => {
    setSavingId(email.id);
    try {
      const res = await api.testSendEmail(email.id);
      if (res.sent) {
        setEmails((prev) =>
          prev.map((e) => (e.id === email.id ? { ...e, status: "Test-sent" } : e))
        );
        notify(res.message);
      } else {
        notify(res.message, "err");
      }
    } catch (e: any) {
      notify(e.message || "Test-send failed", "err");
    } finally {
      setSavingId(null);
    }
  };

  const handleCopy = async (email: GeneratedEmail) => {
    try {
      await navigator.clipboard.writeText(`Subject: ${email.subject}\n\n${email.body}`);
      await api.upsertOutreach({
        founder_id: email.founder_id,
        email_subject: email.subject,
        email_body: email.body,
        status: "Drafted",
        notes: "Copied draft to clipboard",
      });
      notify(`Copied email for ${email.founder_name} and saved to Tracker.`);
    } catch {
      notify("Clipboard permission denied — copy manually from textarea.", "err");
    }
  };

  const addToTracker = async (email: GeneratedEmail, status: "Drafted" | "Sent" = "Drafted") => {
    try {
      await api.upsertOutreach({
        founder_id: email.founder_id,
        email_subject: email.subject,
        email_body: email.body,
        status,
      });
      notify(`Saved ${email.founder_name} to Outreach Tracker (${status}).`);
    } catch (e: any) {
      notify(e.message || "Failed to save to tracker", "err");
    }
  };

  return (
    <div className="space-y-5">
      {/* Safety Banner */}
      <div className="flex flex-col justify-between gap-3 rounded-2xl border border-amber-300 bg-amber-50/80 p-4 text-amber-950 dark:border-amber-800/70 dark:bg-amber-950/40 dark:text-amber-200 md:flex-row md:items-center">
        <div className="flex items-start gap-3">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-amber-600 dark:text-amber-400" />
          <div className="text-xs leading-relaxed">
            <strong className="text-sm">Real sending to founders is disabled by design.</strong>
            <p className="mt-0.5">
              FoundrPing never emails real founders automatically. Use{" "}
              <strong>Test send to myself</strong> (SMTP configured in <code>.env</code>, currently{" "}
              <strong>{health?.smtp_test_send_enabled ? "enabled" : "disabled"}</strong>),{" "}
              <strong>Open in mail client</strong>, or <strong>Copy email</strong>.
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={onGoTracker}
          className="shrink-0 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 dark:bg-white dark:text-slate-900"
        >
          Go to Outreach Tracker →
        </button>
      </div>

      {/* Controls */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold uppercase text-slate-500">Tone:</span>
          {(["friendly", "formal", "concise"] as const).map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => regenerateAll(t)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold capitalize transition ${
                tone === t
                  ? "bg-indigo-600 text-white"
                  : "bg-slate-100 text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300"
              }`}
            >
              {t}
            </button>
          ))}
        </div>
        <label
          title={
            health?.ollama_enabled
              ? "Use local Ollama model with strict grounding validator"
              : "Set OLLAMA_URL in .env to enable optional local LLM drafting"
          }
          className={`flex items-center gap-2 text-xs ${
            health?.ollama_enabled ? "text-slate-700 dark:text-slate-300" : "text-slate-400"
          }`}
        >
          <input
            type="checkbox"
            disabled={!health?.ollama_enabled}
            checked={useOllama}
            onChange={(e) => setUseOllama(e.target.checked)}
            className="rounded border-slate-300"
          />
          Optional local Ollama LLM ({health?.ollama_enabled ? "ready" : "off — template-and-facts active"})
        </label>
      </div>

      {loading && (
        <div className="space-y-4">
          {[1, 2].map((n) => (
            <div key={n} className="h-64 animate-pulse rounded-2xl bg-white dark:bg-slate-900" />
          ))}
        </div>
      )}

      {!loading && emails.length === 0 && (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center dark:border-slate-700 dark:bg-slate-900">
          <p className="text-base font-semibold text-slate-700 dark:text-slate-200">
            No founder drafts yet.
          </p>
          <p className="mt-1 text-sm text-slate-500">
            Select founders in Step 2 (People) and click &ldquo;Draft Emails&rdquo;.
          </p>
        </div>
      )}

      {/* Email Cards */}
      <div className="space-y-5">
        {emails.map((email) => {
          const liveWc = countWords(email.body);
          const subjWc = countWords(email.subject);
          const toAddress = email.best_email_candidate?.email || "";
          const mailtoUrl = `mailto:${encodeURIComponent(toAddress)}?subject=${encodeURIComponent(
            email.subject
          )}&body=${encodeURIComponent(email.body)}`;

          return (
            <div
              key={email.id}
              className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
            >
              {/* Card Header */}
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3 dark:border-slate-800">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-lg font-bold text-slate-900 dark:text-white">
                      {email.founder_name}
                    </h3>
                    <span className="text-xs font-medium text-slate-500">
                      @ {email.startup_name}
                    </span>
                    {email.best_email_candidate && (
                      <span className="rounded-md bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                        {email.best_email_candidate.email} ({email.best_email_candidate.confidence})
                      </span>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  {email.validation_passed ? (
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300">
                      <CheckCircle2 className="h-3.5 w-3.5" /> Grounded & Verified
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2.5 py-0.5 text-xs font-semibold text-rose-700 dark:bg-rose-950/60 dark:text-rose-300">
                      <AlertTriangle className="h-3.5 w-3.5" /> Check Warnings
                    </span>
                  )}

                  <select
                    aria-label={`Status for ${email.founder_name}`}
                    value={email.status}
                    onChange={(e) => saveEdit(email, e.target.value as GeneratedEmail["status"])}
                    className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-semibold dark:border-slate-700 dark:bg-slate-950"
                  >
                    <option value="Drafted">Drafted</option>
                    <option value="Test-sent">Test-sent</option>
                    <option value="Marked as sent">Marked as sent</option>
                  </select>
                </div>
              </div>

              {/* Subject */}
              <div className="mt-4">
                <div className="mb-1 flex items-center justify-between text-xs">
                  <label htmlFor={`subj-${email.id}`} className="font-semibold text-slate-600 dark:text-slate-300">Subject</label>
                  <span className={subjWc >= 8 ? "font-semibold text-rose-600" : "text-slate-400"}>
                    {subjWc} words (limit &lt; 8)
                  </span>
                </div>
                <input
                  id={`subj-${email.id}`}
                  value={email.subject}
                  onChange={(e) => {
                    setDirtyIds((prev) => ({ ...prev, [email.id]: true }));
                    setEmails((prev) =>
                      prev.map((x) => (x.id === email.id ? { ...x, subject: e.target.value } : x))
                    );
                  }}
                  className="w-full rounded-lg border border-slate-200 bg-slate-50/70 px-3 py-2 text-sm font-medium focus:border-indigo-500 focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-950"
                />
              </div>

              {/* Body */}
              <div className="mt-3">
                <div className="mb-1 flex items-center justify-between text-xs">
                  <label htmlFor={`body-${email.id}`} className="font-semibold text-slate-600 dark:text-slate-300">
                    Email Body{" "}
                    {dirtyIds[email.id] && (
                      <span className="ml-1.5 rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800 dark:bg-amber-950 dark:text-amber-300">
                        Edited — click Save &amp; Re-validate
                      </span>
                    )}
                  </label>
                  <span
                    className={
                      liveWc >= 85 && liveWc <= 135
                        ? "font-semibold text-emerald-600"
                        : "font-semibold text-amber-600"
                    }
                  >
                    {liveWc} words (target 90–130)
                  </span>
                </div>
                <textarea
                  id={`body-${email.id}`}
                  rows={7}
                  value={email.body}
                  onChange={(e) => {
                    setDirtyIds((prev) => ({ ...prev, [email.id]: true }));
                    setEmails((prev) =>
                      prev.map((x) => (x.id === email.id ? { ...x, body: e.target.value } : x))
                    );
                  }}
                  className="w-full rounded-lg border border-slate-200 bg-slate-50/70 p-3 text-sm leading-relaxed focus:border-indigo-500 focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-950"
                />
              </div>

              {/* Validation Warnings */}
              {email.validation_warnings.length > 0 && (
                <div className="mt-2 rounded-xl border border-rose-200 bg-rose-50/70 p-2.5 text-xs text-rose-800 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-200">
                  {email.validation_warnings.map((w, idx) => (
                    <div key={idx}>• {w}</div>
                  ))}
                </div>
              )}

              {/* Facts Used Chips */}
              <div className="mt-3 flex flex-wrap items-center gap-1.5">
                <span className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                  Facts used:
                </span>
                {email.facts_used.map((fact, idx) => (
                  <span
                    key={idx}
                    className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-medium text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-200"
                  >
                    {fact}
                  </span>
                ))}
              </div>

              {/* Actions */}
              <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 dark:border-slate-800">
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => saveEdit(email)}
                    disabled={savingId === email.id}
                    className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                  >
                    Save & Re-validate
                  </button>
                  <button
                    type="button"
                    onClick={() => regenerateOne(email)}
                    disabled={savingId === email.id}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                  >
                    <RefreshCw className="h-3.5 w-3.5" /> Regenerate
                  </button>
                  <button
                    type="button"
                    onClick={() => addToTracker(email, "Drafted")}
                    className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                  >
                    + Save to Tracker
                  </button>
                </div>

                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => handleTestSend(email)}
                    disabled={savingId === email.id}
                    title={
                      health?.smtp_test_send_enabled
                        ? "Send test preview to your own SMTP_TEST_TO_EMAIL"
                        : "SMTP env vars unset — click to see setup note"
                    }
                    className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold ${
                      health?.smtp_test_send_enabled
                        ? "bg-amber-600 text-white hover:bg-amber-500"
                        : "border border-slate-200 bg-slate-100 text-slate-500 dark:border-slate-700 dark:bg-slate-800"
                    }`}
                  >
                    <FlaskConical className="h-3.5 w-3.5" />
                    Test send to myself
                  </button>

                  <a
                    href={mailtoUrl}
                    onClick={() => addToTracker(email, "Sent")}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-500"
                  >
                    <Send className="h-3.5 w-3.5" /> Open in mail client
                    <ExternalLink className="h-3 w-3" />
                  </a>

                  <button
                    type="button"
                    onClick={() => handleCopy(email)}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-500"
                  >
                    <ClipboardCopy className="h-3.5 w-3.5" /> Copy email
                  </button>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
