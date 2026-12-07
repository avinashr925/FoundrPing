import React, { useEffect, useId, useState } from "react";
import {
  CheckCircle2,
  FileUp,
  Plus,
  ShieldCheck,
  Sparkles,
  Trash2,
  Wand2,
} from "lucide-react";
import { api } from "../api";
import type { ProjectItem, UserProfile } from "../types";

interface Props {
  profile: UserProfile | null;
  onConfirmed: (profile: UserProfile) => void;
  notify: (msg: string, type?: "ok" | "err") => void;
}

const EMPTY_PROFILE: UserProfile = {
  name: "",
  college: "",
  degree: "",
  grad_year: 2027,
  skills: [],
  interests: ["AI / ML", "DevTools"],
  target_roles: ["SWE Intern"],
  projects: [{ name: "", description: "", tech_stack: [] }],
  past_experience: [],
  preferred_cities: ["Bengaluru", "Remote"],
  raw_summary: "",
  persist_opt_in: false,
};

function TagInput({
  label,
  items,
  placeholder,
  onChange,
}: {
  label: string;
  items: string[];
  placeholder: string;
  onChange: (next: string[]) => void;
}) {
  const inputId = useId();
  const [draft, setDraft] = useState("");
  const add = () => {
    const parts = draft
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    if (!parts.length) return;
    const merged = Array.from(new Set([...items, ...parts]));
    onChange(merged);
    setDraft("");
  };
  return (
    <div>
      <label
        htmlFor={inputId}
        className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300"
      >
        {label}
      </label>
      <div className="mb-2 flex flex-wrap gap-1.5">
        {items.map((item) => (
          <span
            key={item}
            className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-200"
          >
            {item}
            <button
              type="button"
              onClick={() => onChange(items.filter((x) => x !== item))}
              className="ml-0.5 text-indigo-400 hover:text-indigo-700 dark:hover:text-white"
              aria-label={`Remove ${item}`}
            >
              ×
            </button>
          </span>
        ))}
        {items.length === 0 && (
          <span className="text-xs italic text-slate-400">None added yet</span>
        )}
      </div>
      <div className="flex gap-2">
        <input
          id={inputId}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              add();
            }
          }}
          placeholder={placeholder}
          className="w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
        />
        <button
          type="button"
          onClick={add}
          className="shrink-0 rounded-lg border border-slate-200 bg-slate-100 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-200 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
        >
          Add
        </button>
      </div>
    </div>
  );
}

export const Step1Profile: React.FC<Props> = ({ profile, onConfirmed, notify }) => {
  const [draft, setDraft] = useState<UserProfile>(profile || EMPTY_PROFILE);
  const [reviewReady, setReviewReady] = useState<boolean>(Boolean(profile));
  const [extractionNotes, setExtractionNotes] = useState<string[]>([]);
  const [rawText, setRawText] = useState("");
  const [showPaste, setShowPaste] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (profile) {
      setDraft(profile);
      setReviewReady(true);
    } else {
      setDraft(EMPTY_PROFILE);
      setReviewReady(false);
      setExtractionNotes([]);
    }
  }, [profile]);

  const handleSample = async () => {
    setLoading(true);
    try {
      const sp = await api.getSampleProfile();
      setDraft(sp);
      setExtractionNotes([
        "Loaded sample SWE student profile (Aarav Mehta, IIT Madras).",
        "Review or edit any field below, then click Confirm & Find Founders.",
      ]);
      setReviewReady(true);
      notify("Loaded sample profile — review facts below.");
    } catch (e: any) {
      notify(e.message || "Failed to load sample profile", "err");
    } finally {
      setLoading(false);
    }
  };

  const formId = useId();
  const handleFileUpload = async (file: File) => {
    const lower = file.name.toLowerCase();
    if (!lower.endsWith(".pdf") && !lower.endsWith(".docx")) {
      notify("Only .pdf and .docx CV files are supported.", "err");
      return;
    }
    if (file.size === 0) {
      notify("Uploaded file is empty.", "err");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      notify("CV file exceeds 5 MB limit.", "err");
      return;
    }
    setLoading(true);
    try {
      const res = await api.parseCVFile(file);
      setDraft(res.extracted);
      setExtractionNotes(res.extraction_notes);
      setReviewReady(true);
      notify(`Parsed ${res.filename || "CV"} — verify extracted facts below.`);
    } catch (e: any) {
      notify(e.message || "Could not parse CV file", "err");
    } finally {
      setLoading(false);
    }
  };

  const handleParseText = async () => {
    if (!rawText.trim()) return;
    setLoading(true);
    try {
      const res = await api.parseCVText(rawText);
      setDraft(res.extracted);
      setExtractionNotes(res.extraction_notes);
      setReviewReady(true);
      setShowPaste(false);
      notify("Extracted structured facts from pasted text.");
    } catch (e: any) {
      notify(e.message || "Failed to parse text", "err");
    } finally {
      setLoading(false);
    }
  };

  const handleConfirm = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!draft.name.trim()) {
      notify("Please enter your name before confirming.", "err");
      return;
    }
    if (draft.grad_year !== null && (draft.grad_year < 1990 || draft.grad_year > 2035)) {
      notify("Graduation year must be between 1990 and 2035.", "err");
      return;
    }
    setLoading(true);
    try {
      const saved = await api.confirmProfile({
        ...draft,
        name: draft.name.trim(),
        college: draft.college?.trim() || null,
        degree: draft.degree?.trim() || null,
        raw_summary: draft.raw_summary?.trim() || null,
        projects: draft.projects.filter((p) => p.name.trim()),
      });
      notify("Profile confirmed! Ranking Indian startup founders...");
      onConfirmed(saved);
    } catch (err: any) {
      notify(err.message || "Failed to confirm profile", "err");
    } finally {
      setLoading(false);
    }
  };

  const updateProject = (idx: number, patch: Partial<ProjectItem>) => {
    const next = [...draft.projects];
    next[idx] = { ...next[idx], ...patch };
    setDraft({ ...draft, projects: next });
  };

  return (
    <div className="space-y-6">
      {/* Intake card */}
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
          <div>
            <h2 className="text-xl font-bold text-slate-900 dark:text-white">
              1. Add your engineering background
            </h2>
            <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
              Upload your CV (PDF/DOCX), paste resume text, fill manually, or try our 1-click sample profile.
              Nothing is used in outreach until you confirm it.
            </p>
          </div>
          <button
            type="button"
            onClick={handleSample}
            disabled={loading}
            className="inline-flex items-center gap-2 self-start rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-indigo-500 disabled:opacity-50"
          >
            <Sparkles className="h-4 w-4" />
            Try with sample profile
          </button>
        </div>

        <div className="mt-5 grid gap-4 md:grid-cols-3">
          <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50/70 p-5 text-center transition hover:border-indigo-400 hover:bg-indigo-50/30 dark:border-slate-700 dark:bg-slate-950/40 dark:hover:border-indigo-500">
            <FileUp className="mb-2 h-6 w-6 text-indigo-500" />
            <span className="text-sm font-semibold text-slate-800 dark:text-slate-200">
              Upload CV (.pdf or .docx)
            </span>
            <span className="mt-0.5 text-xs text-slate-500">Max 5 MB • Parsed in memory</span>
            <input
              type="file"
              accept=".pdf,.docx"
              className="hidden"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) handleFileUpload(file);
                e.target.value = "";
              }}
            />
          </label>

          <button
            type="button"
            onClick={() => setShowPaste(!showPaste)}
            className="flex flex-col items-center justify-center rounded-xl border border-slate-200 bg-white p-5 text-center transition hover:border-indigo-400 dark:border-slate-800 dark:bg-slate-950/40"
          >
            <Wand2 className="mb-2 h-6 w-6 text-emerald-500" />
            <span className="text-sm font-semibold text-slate-800 dark:text-slate-200">
              Paste resume text
            </span>
            <span className="mt-0.5 text-xs text-slate-500">Extract skills & projects instantly</span>
          </button>

          <button
            type="button"
            onClick={() => {
              setDraft(EMPTY_PROFILE);
              setExtractionNotes(["Manual mode — fill in your verified background below."]);
              setReviewReady(true);
            }}
            className="flex flex-col items-center justify-center rounded-xl border border-slate-200 bg-white p-5 text-center transition hover:border-indigo-400 dark:border-slate-800 dark:bg-slate-950/40"
          >
            <Plus className="mb-2 h-6 w-6 text-amber-500" />
            <span className="text-sm font-semibold text-slate-800 dark:text-slate-200">
              Fill short form manually
            </span>
            <span className="mt-0.5 text-xs text-slate-500">Takes ~60 seconds</span>
          </button>
        </div>

        {showPaste && (
          <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950/60">
            <textarea
              rows={5}
              value={rawText}
              onChange={(e) => setRawText(e.target.value)}
              placeholder="Paste your resume text here..."
              className="w-full rounded-lg border border-slate-200 bg-white p-3 text-sm dark:border-slate-700 dark:bg-slate-900"
            />
            <div className="mt-2 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowPaste(false)}
                className="rounded-lg px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-200 dark:text-slate-300"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleParseText}
                disabled={loading}
                className="rounded-lg bg-emerald-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-emerald-500"
              >
                Extract Facts
              </button>
            </div>
          </div>
        )}

        <div className="mt-4 flex items-start gap-2 rounded-xl bg-slate-100/80 px-3.5 py-2.5 text-xs text-slate-600 dark:bg-slate-800/60 dark:text-slate-300">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
          <span>
            <strong>Privacy note:</strong> Uploaded CVs are parsed in memory and never saved to disk. Only the
            structured facts you confirm below are stored for your browser session ID (ephemeral on free Hugging Face Spaces restarts).
          </span>
        </div>
      </div>

      {/* Editable Review Step ("Is this right?") */}
      {reviewReady && (
        <form
          onSubmit={handleConfirm}
          className="rounded-2xl border border-indigo-200/80 bg-white p-6 shadow-sm dark:border-indigo-900/50 dark:bg-slate-900"
        >
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-4 dark:border-slate-800">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-700 dark:bg-amber-950/60 dark:text-amber-300">
                Fact Review Step — &ldquo;Is this right?&rdquo;
              </span>
              <h3 className="mt-1 text-lg font-bold text-slate-900 dark:text-white">
                Verify & edit your extracted facts before matching
              </h3>
            </div>
            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-emerald-500 disabled:opacity-50"
            >
              <CheckCircle2 className="h-4 w-4" />
              Confirm & Find Founders
            </button>
          </div>

          {extractionNotes.length > 0 && (
            <ul className="mb-5 space-y-1 rounded-xl bg-indigo-50/70 p-3 text-xs text-indigo-800 dark:bg-indigo-950/40 dark:text-indigo-200">
              {extractionNotes.map((n, i) => (
                <li key={i}>• {n}</li>
              ))}
            </ul>
          )}

          <div className="grid gap-4 md:grid-cols-4">
            <div>
              <label htmlFor={`${formId}-name`} className="mb-1 block text-xs font-semibold uppercase text-slate-600 dark:text-slate-300">
                Full Name *
              </label>
              <input
                id={`${formId}-name`}
                required
                value={draft.name}
                onChange={(e) => setDraft({ ...draft, name: e.target.value })}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
              />
            </div>
            <div>
              <label htmlFor={`${formId}-college`} className="mb-1 block text-xs font-semibold uppercase text-slate-600 dark:text-slate-300">
                College / University
              </label>
              <input
                id={`${formId}-college`}
                value={draft.college || ""}
                onChange={(e) => setDraft({ ...draft, college: e.target.value })}
                placeholder="e.g., IIT Madras, BITS Pilani"
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
              />
            </div>
            <div>
              <label htmlFor={`${formId}-degree`} className="mb-1 block text-xs font-semibold uppercase text-slate-600 dark:text-slate-300">
                Degree & Branch
              </label>
              <input
                id={`${formId}-degree`}
                value={draft.degree || ""}
                onChange={(e) => setDraft({ ...draft, degree: e.target.value })}
                placeholder="e.g., B.Tech CSE"
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
              />
            </div>
            <div>
              <label htmlFor={`${formId}-grad`} className="mb-1 block text-xs font-semibold uppercase text-slate-600 dark:text-slate-300">
                Grad Year
              </label>
              <input
                id={`${formId}-grad`}
                type="number"
                min={1990}
                max={2035}
                value={draft.grad_year || ""}
                onChange={(e) =>
                  setDraft({ ...draft, grad_year: e.target.value ? Number(e.target.value) : null })
                }
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
              />
            </div>
          </div>

          <div className="mt-5 grid gap-5 md:grid-cols-2">
            <TagInput
              label="Technical Skills"
              items={draft.skills}
              placeholder="Add skill (e.g. Python, Go, React) and press Enter"
              onChange={(skills) => setDraft({ ...draft, skills })}
            />
            <TagInput
              label="Sector Interests"
              items={draft.interests}
              placeholder="e.g. AI / ML, DevTools, Fintech, SaaS"
              onChange={(interests) => setDraft({ ...draft, interests })}
            />
            <TagInput
              label="Target Roles"
              items={draft.target_roles}
              placeholder="e.g. Backend Engineer Intern, ML Engineer"
              onChange={(target_roles) => setDraft({ ...draft, target_roles })}
            />
            <TagInput
              label="Preferred Cities / Remote"
              items={draft.preferred_cities}
              placeholder="e.g. Bengaluru, Delhi NCR, Mumbai, Remote"
              onChange={(preferred_cities) => setDraft({ ...draft, preferred_cities })}
            />
          </div>

          <div className="mt-5">
            <TagInput
              label="Past Internships / Experience"
              items={draft.past_experience}
              placeholder="e.g. Backend Intern at campus startup"
              onChange={(past_experience) => setDraft({ ...draft, past_experience })}
            />
          </div>

          {/* Projects */}
          <div className="mt-6">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300">
                Key Projects (used for concrete email hooks)
              </span>
              <button
                type="button"
                onClick={() =>
                  setDraft({
                    ...draft,
                    projects: [...draft.projects, { name: "", description: "", tech_stack: [] }],
                  })
                }
                className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:underline dark:text-indigo-400"
              >
                <Plus className="h-3.5 w-3.5" /> Add Project
              </button>
            </div>
            <div className="space-y-3">
              {draft.projects.map((proj, idx) => (
                <div
                  key={idx}
                  className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 dark:border-slate-800 dark:bg-slate-950/50"
                >
                  <div className="flex items-center gap-3">
                    <input
                      value={proj.name}
                      onChange={(e) => updateProject(idx, { name: e.target.value })}
                      placeholder="Project name (e.g., TraceLite)"
                      className="w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm font-medium dark:border-slate-700 dark:bg-slate-900"
                    />
                    <input
                      value={proj.tech_stack.join(", ")}
                      onChange={(e) =>
                        updateProject(idx, {
                          tech_stack: e.target.value
                            .split(",")
                            .map((s) => s.trim())
                            .filter(Boolean),
                        })
                      }
                      placeholder="Tech stack (comma separated)"
                      className="w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-900"
                    />
                    <button
                      type="button"
                      onClick={() =>
                        setDraft({
                          ...draft,
                          projects: draft.projects.filter((_, i) => i !== idx),
                        })
                      }
                      className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                      aria-label="Remove project"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                  <textarea
                    rows={2}
                    value={proj.description}
                    onChange={(e) => updateProject(idx, { description: e.target.value })}
                    placeholder="One sentence on what you built and its measurable scale or behavior..."
                    className="mt-2 w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-900"
                  />
                </div>
              ))}
            </div>
          </div>

          <div className="mt-5 flex flex-wrap items-center justify-between gap-4 border-t border-slate-100 pt-4 dark:border-slate-800">
            <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-400">
              <input
                type="checkbox"
                checked={draft.persist_opt_in}
                onChange={(e) => setDraft({ ...draft, persist_opt_in: e.target.checked })}
                className="rounded border-slate-300"
              />
              Remember my confirmed profile in this browser session (no raw CV file is saved)
            </label>
            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-emerald-500 disabled:opacity-50"
            >
              <CheckCircle2 className="h-4 w-4" />
              Confirm & Find Founders
            </button>
          </div>
        </form>
      )}
    </div>
  );
};
