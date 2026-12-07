import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  BadgeCheck,
  Building2,
  ChevronDown,
  ChevronUp,
  Info,
  Mail,
  MapPin,
  Search,
  Sparkles,
} from "lucide-react";
import { api } from "../api";
import type { MatchedFounder } from "../types";

interface Props {
  hasProfile: boolean;
  selectedFounderIds: string[];
  onToggleSelect: (id: string) => void;
  onSelectBatch: (ids: string[]) => void;
  onOpenFounder: (item: MatchedFounder) => void;
  onProceedToEmails: () => void;
  notify: (msg: string, type?: "ok" | "err") => void;
}

export const Step2People: React.FC<Props> = ({
  hasProfile,
  selectedFounderIds,
  onToggleSelect,
  onSelectBatch,
  onOpenFounder,
  onProceedToEmails,
  notify,
}) => {
  const [items, setItems] = useState<MatchedFounder[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState<{
    sectors: string[];
    cities: string[];
    stages: string[];
    stacks: string[];
  }>({ sectors: [], cities: [], stages: [], stacks: [] });

  const [q, setQ] = useState("");
  const [debouncedQ, setDebouncedQ] = useState("");
  const [sector, setSector] = useState("");
  const [city, setCity] = useState("");
  const [stage, setStage] = useState("");
  const [stack, setStack] = useState("");
  const [sort, setSort] = useState("match");
  const [includeUnverified, setIncludeUnverified] = useState(false);
  const [expandedScoreId, setExpandedScoreId] = useState<string | null>(null);

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedQ(q), 200);
    return () => clearTimeout(timer);
  }, [q]);

  useEffect(() => {
    api.getFilters().then(setFilters).catch(() => {});
  }, []);

  useEffect(() => {
    let active = true;
    setLoading(true);
    api
      .listFounders({
        q: debouncedQ,
        sector,
        city,
        stage,
        stack,
        sort,
        include_unverified: includeUnverified,
        limit: 250,
      })
      .then((res) => {
        if (!active) return;
        setItems(res.items);
        setTotal(res.total);
      })
      .catch((err) => notify(err.message || "Failed to load founders", "err"))
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [debouncedQ, sector, city, stage, stack, sort, includeUnverified, hasProfile]);

  const selectTop5 = () => {
    const topIds = items.slice(0, 5).map((it) => it.founder.id);
    onSelectBatch(topIds);
    notify(`Selected top ${topIds.length} founders for email drafting.`);
  };

  return (
    <div className="space-y-5">
      {/* Header & Selection Bar */}
      <div className="flex flex-col justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 md:flex-row md:items-center">
        <div>
          <h2 className="text-xl font-bold text-slate-900 dark:text-white">
            2. Find the right founders ({total} matching)
          </h2>
          <p className="mt-0.5 text-sm text-slate-600 dark:text-slate-400">
            {hasProfile
              ? "Ranked by semantic profile alignment, shared stack, warm paths, role fit, and startup quality."
              : "Confirm your background in Step 1 to unlock personalized ranking scores."}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={selectTop5}
            disabled={items.length === 0}
            className="rounded-xl border border-indigo-200 bg-indigo-50 px-3.5 py-2 text-xs font-semibold text-indigo-700 hover:bg-indigo-100 dark:border-indigo-900 dark:bg-indigo-950/60 dark:text-indigo-200"
          >
            Select Top 5
          </button>
          {selectedFounderIds.length > 0 && (
            <button
              type="button"
              onClick={() => onSelectBatch([])}
              className="rounded-xl border border-slate-200 px-3 py-2 text-xs font-medium text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300"
            >
              Clear ({selectedFounderIds.length})
            </button>
          )}
          <button
            type="button"
            onClick={onProceedToEmails}
            disabled={selectedFounderIds.length === 0}
            className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-40"
          >
            <Mail className="h-4 w-4" />
            Draft Emails ({selectedFounderIds.length})
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900 md:grid-cols-6">
        <div className="relative md:col-span-2">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search startup, founder, stack..."
            className="w-full rounded-lg border border-slate-200 bg-slate-50 py-2 pl-9 pr-3 text-sm focus:border-indigo-500 focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-950"
          />
        </div>
        <select
          aria-label="Filter by sector"
          value={sector}
          onChange={(e) => setSector(e.target.value)}
          className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Sectors</option>
          {filters.sectors.map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
        <select
          aria-label="Filter by city"
          value={city}
          onChange={(e) => setCity(e.target.value)}
          className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Cities</option>
          {filters.cities.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
        <select
          aria-label="Filter by stage"
          value={stage}
          onChange={(e) => setStage(e.target.value)}
          className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Stages</option>
          {filters.stages.map((st) => (
            <option key={st} value={st}>{st}</option>
          ))}
        </select>
        <select
          aria-label="Filter by stack"
          value={stack}
          onChange={(e) => setStack(e.target.value)}
          className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Stacks</option>
          {filters.stacks.map((sk) => (
            <option key={sk} value={sk}>{sk}</option>
          ))}
        </select>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-1 md:col-span-6">
          <div className="flex items-center gap-3 text-xs">
            <label className="flex items-center gap-1.5 text-slate-600 dark:text-slate-400">
              <input
                type="checkbox"
                checked={includeUnverified}
                onChange={(e) => setIncludeUnverified(e.target.checked)}
                className="rounded border-slate-300"
              />
              Show unverified records (flagged)
            </label>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <span className="text-slate-500">Sort by:</span>
            <select
              aria-label="Sort founders"
              value={sort}
              onChange={(e) => setSort(e.target.value)}
              className="rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium dark:border-slate-700 dark:bg-slate-950"
            >
              <option value="match">Best Match</option>
              <option value="stage">Stage (Seed → Series C)</option>
              <option value="name">Founder Name (A–Z)</option>
            </select>
          </div>
        </div>
      </div>

      {/* Skeleton Loader */}
      {loading && (
        <div className="grid gap-4 md:grid-cols-2">
          {[1, 2, 3, 4].map((n) => (
            <div
              key={n}
              className="h-48 animate-pulse rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900"
            />
          ))}
        </div>
      )}

      {/* Empty State */}
      {!loading && items.length === 0 && (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center dark:border-slate-700 dark:bg-slate-900">
          <p className="text-base font-semibold text-slate-700 dark:text-slate-200">
            No founders matched those filters.
          </p>
          <p className="mt-1 text-sm text-slate-500">
            Try clearing a city, sector, or stack filter.
          </p>
        </div>
      )}

      {/* Results Grid */}
      {!loading && items.length > 0 && (
        <div className="grid gap-4 md:grid-cols-2">
          {items.map((item) => {
            const { founder, score_breakdown: sb, why_this_person, warm_path_hints } = item;
            const s = founder.startup;
            const selected = selectedFounderIds.includes(founder.id);
            const isVerified = founder.verified && s.verified;
            const expanded = expandedScoreId === founder.id;

            return (
              <div
                key={founder.id}
                className={`flex flex-col justify-between rounded-2xl border p-5 transition ${
                  selected
                    ? "border-indigo-500 bg-indigo-50/30 shadow-md dark:border-indigo-500 dark:bg-indigo-950/20"
                    : "border-slate-200 bg-white shadow-sm hover:border-slate-300 dark:border-slate-800 dark:bg-slate-900 dark:hover:border-slate-700"
                }`}
              >
                <div>
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex items-start gap-3">
                      <input
                        type="checkbox"
                        checked={selected}
                        onChange={() => onToggleSelect(founder.id)}
                        aria-label={`Select ${founder.name}`}
                        className="mt-1 h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                      />
                      <div>
                        <div className="flex flex-wrap items-center gap-2">
                          <button
                            type="button"
                            onClick={() => onOpenFounder(item)}
                            className="text-left text-base font-bold text-slate-900 hover:text-indigo-600 dark:text-white dark:hover:text-indigo-400"
                          >
                            {founder.name}
                          </button>
                          {isVerified ? (
                            <span
                              title="Verified against cited public source"
                              className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300"
                            >
                              <BadgeCheck className="h-3 w-3" /> Verified
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2 py-0.5 text-[11px] font-semibold text-amber-700 dark:bg-amber-950/60 dark:text-amber-300">
                              <AlertTriangle className="h-3 w-3" /> Unverified
                            </span>
                          )}
                        </div>
                        <p className="text-xs font-medium text-slate-600 dark:text-slate-400">
                          {founder.role} at{" "}
                          <span className="font-semibold text-slate-800 dark:text-slate-200">
                            {s.name}
                          </span>
                        </p>
                      </div>
                    </div>

                    {hasProfile && (
                      <div className="text-right">
                        <div className="text-lg font-extrabold text-indigo-600 dark:text-indigo-400">
                          {sb.total_score.toFixed(0)}
                          <span className="text-xs font-normal text-slate-400">/100</span>
                        </div>
                        <button
                          type="button"
                          onClick={() => setExpandedScoreId(expanded ? null : founder.id)}
                          className="inline-flex items-center gap-0.5 text-[11px] font-medium text-slate-500 hover:text-indigo-600"
                        >
                          <Info className="h-3 w-3" /> Breakdown
                          {expanded ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
                        </button>
                      </div>
                    )}
                  </div>

                  {/* Animated match bar */}
                  {hasProfile && (
                    <div className="mt-2.5 h-1.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                      <div
                        className="animate-bar h-full rounded-full bg-gradient-to-r from-indigo-500 to-emerald-500"
                        style={{ width: `${Math.min(100, Math.max(4, sb.total_score))}%` }}
                      />
                    </div>
                  )}

                  {/* Expandable Score Breakdown */}
                  {expanded && hasProfile && (
                    <div className="mt-2.5 grid grid-cols-2 gap-x-4 gap-y-1 rounded-xl bg-slate-50 p-2.5 text-[11px] text-slate-600 dark:bg-slate-950 dark:text-slate-300">
                      <div>Semantic ({sb.scorer_backend}): <strong>{sb.semantic_similarity}%</strong></div>
                      <div>Skill overlap: <strong>{sb.skill_overlap}%</strong></div>
                      <div>Warm path: <strong>{sb.warm_path_overlap}%</strong></div>
                      <div>Role fit: <strong>{sb.role_fit}%</strong></div>
                      <div>Startup quality: <strong>{sb.startup_quality}%</strong></div>
                    </div>
                  )}

                  {/* Meta pills */}
                  <div className="mt-3 flex flex-wrap items-center gap-1.5 text-xs text-slate-600 dark:text-slate-300">
                    <span className="inline-flex items-center gap-1 rounded-md bg-slate-100 px-2 py-0.5 dark:bg-slate-800">
                      <Building2 className="h-3 w-3" /> {s.sector}
                    </span>
                    <span className="inline-flex items-center gap-1 rounded-md bg-slate-100 px-2 py-0.5 dark:bg-slate-800">
                      <MapPin className="h-3 w-3" /> {s.city}
                    </span>
                    <span className="rounded-md bg-slate-100 px-2 py-0.5 font-medium dark:bg-slate-800">
                      {s.stage}
                    </span>
                  </div>

                  <p className="mt-2.5 line-clamp-2 text-xs leading-relaxed text-slate-600 dark:text-slate-400">
                    {s.one_liner}
                  </p>

                  {/* Why this person chips */}
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {why_this_person.slice(0, 3).map((reason, idx) => (
                      <span
                        key={idx}
                        className="rounded-lg bg-emerald-50/80 px-2 py-1 text-[11px] font-medium text-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-200"
                      >
                        {reason}
                      </span>
                    ))}
                    {warm_path_hints.length > 0 && (
                      <span className="inline-flex items-center gap-1 rounded-lg bg-amber-50 px-2 py-1 text-[11px] font-semibold text-amber-800 dark:bg-amber-950/60 dark:text-amber-200">
                        <Sparkles className="h-3 w-3" /> Warm Path
                      </span>
                    )}
                  </div>
                </div>

                <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 dark:border-slate-800">
                  <div className="flex flex-wrap gap-1">
                    {s.stack_tags.slice(0, 3).map((tag) => (
                      <span key={tag} className="font-mono text-[10px] text-slate-500 dark:text-slate-400">
                        #{tag}
                      </span>
                    ))}
                  </div>
                  <button
                    type="button"
                    onClick={() => onOpenFounder(item)}
                    className="text-xs font-semibold text-indigo-600 hover:underline dark:text-indigo-400"
                  >
                    View Profile & Citations →
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
