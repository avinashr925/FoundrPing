import React, { useEffect, useState } from "react";
import {
  BellRing,
  ClipboardCopy,
  Download,
  Trash2,
  X,
} from "lucide-react";
import { api } from "../api";
import type { OutreachItem } from "../types";

interface Props {
  notify: (msg: string, type?: "ok" | "err") => void;
}

const STATUSES: OutreachItem["status"][] = [
  "Drafted",
  "Sent",
  "Replied",
  "Follow-up due",
  "Closed",
];

const STATUS_STYLES: Record<string, string> = {
  Drafted: "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200",
  Sent: "bg-indigo-100 text-indigo-800 dark:bg-indigo-950 dark:text-indigo-200",
  Replied: "bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-200",
  "Follow-up due": "bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-200",
  Closed: "bg-slate-200 text-slate-600 dark:bg-slate-800 dark:text-slate-400",
};

export const Step4Tracker: React.FC<Props> = ({ notify }) => {
  const [items, setItems] = useState<OutreachItem[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [followupModal, setFollowupModal] = useState<OutreachItem | null>(null);

  const load = () => {
    setLoading(true);
    api
      .listOutreach()
      .then(setItems)
      .catch((e) => notify(e.message || "Failed to load tracker", "err"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  useEffect(() => {
    if (!followupModal) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setFollowupModal(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [followupModal]);

  const handleUpdate = async (
    id: string,
    patch: Partial<Pick<OutreachItem, "status" | "notes" | "last_contacted_date" | "next_followup_date">>
  ) => {
    try {
      const updated = await api.updateOutreach(id, patch);
      setItems((prev) => prev.map((it) => (it.id === id ? updated : it)));
      notify("Tracker updated.");
    } catch (e: any) {
      notify(e.message || "Update failed", "err");
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await api.deleteOutreach(id);
      setItems((prev) => prev.filter((it) => it.id !== id));
      notify("Removed from tracker.");
    } catch (e: any) {
      notify(e.message || "Delete failed", "err");
    }
  };

  const handleExport = async () => {
    try {
      await api.downloadOutreachCSV();
      notify("Exported foundrping_outreach.csv");
    } catch (e: any) {
      notify(e.message || "CSV export failed", "err");
    }
  };

  const counts = STATUSES.reduce((acc, st) => {
    acc[st] = items.filter((i) => i.status === st).length;
    return acc;
  }, {} as Record<string, number>);

  const visibleItems = statusFilter
    ? items.filter((i) => i.status === statusFilter)
    : items;

  return (
    <div className="space-y-5">
      {/* Summary & Export */}
      <div className="flex flex-col justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 md:flex-row md:items-center">
        <div>
          <h2 className="text-xl font-bold text-slate-900 dark:text-white">
            4. Outreach Tracker
          </h2>
          <p className="mt-0.5 text-sm text-slate-600 dark:text-slate-400">
            Track replies, notes, and 5–7 day follow-up reminders. Export anytime to CSV.
          </p>
        </div>
        <button
          type="button"
          onClick={handleExport}
          className="inline-flex items-center gap-2 self-start rounded-xl bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-500"
        >
          <Download className="h-4 w-4" /> Export CSV
        </button>
      </div>

      {/* KPI Filter Pills */}
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => setStatusFilter("")}
          className={`rounded-xl px-3.5 py-2 text-xs font-semibold ${
            statusFilter === ""
              ? "bg-indigo-600 text-white"
              : "border border-slate-200 bg-white text-slate-700 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300"
          }`}
        >
          All ({items.length})
        </button>
        {STATUSES.map((st) => (
          <button
            key={st}
            type="button"
            onClick={() => setStatusFilter(st)}
            className={`rounded-xl px-3.5 py-2 text-xs font-semibold ${
              statusFilter === st
                ? "bg-indigo-600 text-white"
                : "border border-slate-200 bg-white text-slate-700 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300"
            }`}
          >
            {st} ({counts[st] || 0})
          </button>
        ))}
      </div>

      {loading && <div className="h-40 animate-pulse rounded-2xl bg-white dark:bg-slate-900" />}

      {!loading && visibleItems.length === 0 && (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center dark:border-slate-700 dark:bg-slate-900">
          <p className="text-base font-semibold text-slate-700 dark:text-slate-200">
            {items.length === 0 ? "No tracked outreach yet." : `No outreach items in "${statusFilter}".`}
          </p>
          <p className="mt-1 text-sm text-slate-500">
            {items.length === 0
              ? "Save, copy, or mark an email as sent in Step 3 to track it here."
              : "Select another status filter above to see all entries."}
          </p>
        </div>
      )}

      {!loading && visibleItems.length > 0 && (
        <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <table className="min-w-full divide-y divide-slate-200 text-sm dark:divide-slate-800">
            <thead className="bg-slate-50 text-left text-xs font-bold uppercase tracking-wide text-slate-500 dark:bg-slate-950">
              <tr>
                <th className="px-4 py-3">Founder / Startup</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Sent Date</th>
                <th className="px-4 py-3">Follow-up Date</th>
                <th className="px-4 py-3">Notes</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {visibleItems.map((item) => (
                <tr key={item.id} className="align-top">
                  <td className="px-4 py-3">
                    <div className="font-semibold text-slate-900 dark:text-white">
                      {item.founder_name}
                    </div>
                    <div className="text-xs text-slate-500">{item.startup_name}</div>
                    {item.followup_suggested && (
                      <button
                        type="button"
                        onClick={() => setFollowupModal(item)}
                        className="mt-1 inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-800 hover:bg-amber-200 dark:bg-amber-950 dark:text-amber-200"
                      >
                        <BellRing className="h-3 w-3" /> Follow-up suggested
                      </button>
                    )}
                  </td>

                  <td className="px-4 py-3">
                    <select
                      aria-label={`Status for ${item.founder_name}`}
                      value={item.status}
                      onChange={(e) =>
                        handleUpdate(item.id, { status: e.target.value as OutreachItem["status"] })
                      }
                      className={`rounded-lg px-2.5 py-1 text-xs font-semibold ${
                        STATUS_STYLES[item.status] || STATUS_STYLES.Drafted
                      }`}
                    >
                      {STATUSES.map((st) => (
                        <option key={st} value={st}>
                          {st}
                        </option>
                      ))}
                    </select>
                  </td>

                  <td className="px-4 py-3">
                    <input
                      aria-label={`Sent date for ${item.founder_name}`}
                      type="date"
                      value={item.last_contacted_date || ""}
                      onChange={(e) =>
                        handleUpdate(item.id, { last_contacted_date: e.target.value })
                      }
                      className="rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-xs dark:border-slate-700 dark:bg-slate-950"
                    />
                  </td>

                  <td className="px-4 py-3">
                    <input
                      aria-label={`Follow-up date for ${item.founder_name}`}
                      type="date"
                      value={item.next_followup_date || ""}
                      onChange={(e) =>
                        handleUpdate(item.id, { next_followup_date: e.target.value })
                      }
                      className="rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-xs dark:border-slate-700 dark:bg-slate-950"
                    />
                  </td>

                  <td className="px-4 py-3">
                    <input
                      key={`${item.id}-${item.notes}`}
                      aria-label={`Notes for ${item.founder_name}`}
                      defaultValue={item.notes}
                      onBlur={(e) => {
                        if (e.target.value !== item.notes) {
                          handleUpdate(item.id, { notes: e.target.value });
                        }
                      }}
                      placeholder="Add note..."
                      className="w-48 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs dark:border-slate-700 dark:bg-slate-950"
                    />
                  </td>

                  <td className="px-4 py-3 text-right">
                    <button
                      type="button"
                      onClick={() => handleDelete(item.id)}
                      className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                      aria-label={`Delete ${item.founder_name}`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Follow-up Template Modal */}
      {followupModal && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={`Suggested Follow-Up for ${followupModal.founder_name}`}
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4"
        >
          <div className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-xl dark:bg-slate-900">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">
                Suggested Follow-Up ({followupModal.founder_name})
              </h3>
              <button
                type="button"
                aria-label="Close follow-up modal"
                onClick={() => setFollowupModal(null)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-100"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <p className="mt-1 text-xs text-slate-500">
              Polite 5–7 day bump referencing your original note:
            </p>
            <textarea
              readOnly
              rows={6}
              value={followupModal.suggested_followup_template || ""}
              className="mt-3 w-full rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm dark:border-slate-700 dark:bg-slate-950"
            />
            <div className="mt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={async () => {
                  try {
                    await navigator.clipboard.writeText(followupModal.suggested_followup_template || "");
                    notify("Follow-up template copied!");
                    setFollowupModal(null);
                  } catch {
                    notify("Clipboard permission denied — copy manually from textarea.", "err");
                  }
                }}
                className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-500"
              >
                <ClipboardCopy className="h-3.5 w-3.5" /> Copy Follow-up
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
