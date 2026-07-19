"use client";

import { useEffect, useState } from "react";

import { api } from "@/lib/api";
import type { Internship } from "@/lib/types";

const SITE_BADGE: Record<string, string> = {
  internshala: "bg-sky-100 text-sky-700 dark:bg-sky-950 dark:text-sky-300",
  naukri: "bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300",
  unstop: "bg-fuchsia-100 text-fuchsia-700 dark:bg-fuchsia-950 dark:text-fuchsia-300",
};

const STATUS_BADGE: Record<string, string> = {
  found: "bg-neutral-100 text-neutral-600 dark:bg-neutral-800 dark:text-neutral-300",
  applying: "bg-indigo-100 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300",
  applied: "bg-green-100 text-green-700 dark:bg-green-950 dark:text-green-300",
  failed: "bg-red-100 text-red-700 dark:bg-red-950 dark:text-red-300",
  skipped_external: "bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300",
  skipped_limit: "bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300",
};

export default function InternshipsPage() {
  const [items, setItems] = useState<Internship[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let stop = false;
    async function load() {
      try {
        const data = await api<Internship[]>("/internships");
        if (!stop) setItems(data);
      } catch {
        /* ignore */
      } finally {
        if (!stop) setLoading(false);
      }
    }
    load();
    // Poll so the table fills live during a run.
    const t = setInterval(load, 3000);
    return () => {
      stop = true;
      clearInterval(t);
    };
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Found Internships</h1>
        <p className="mt-1 text-neutral-500">
          Every listing the agent discovered. Fills live during a run.
        </p>
      </div>

      {loading ? (
        <p className="text-sm text-neutral-400">Loading…</p>
      ) : items.length === 0 ? (
        <div className="rounded-xl border border-dashed border-neutral-300 px-6 py-12 text-center text-sm text-neutral-400 dark:border-neutral-700">
          No internships yet — start a run from the Home page.
        </div>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-neutral-200 dark:border-neutral-800">
          <table className="w-full text-sm">
            <thead className="bg-neutral-50 text-left text-xs uppercase text-neutral-500 dark:bg-neutral-900">
              <tr>
                <th className="px-4 py-3 font-medium">Site</th>
                <th className="px-4 py-3 font-medium">Role</th>
                <th className="px-4 py-3 font-medium">Company</th>
                <th className="px-4 py-3 font-medium">Stipend</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium"></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-100 dark:divide-neutral-800">
              {items.map((it) => (
                <tr key={it.id}>
                  <td className="px-4 py-3">
                    <span className={`rounded-full px-2 py-0.5 text-xs ${SITE_BADGE[it.site] ?? ""}`}>
                      {it.site}
                    </span>
                  </td>
                  <td className="px-4 py-3 font-medium">{it.title ?? "—"}</td>
                  <td className="px-4 py-3 text-neutral-600 dark:text-neutral-300">
                    {it.company ?? "—"}
                  </td>
                  <td className="px-4 py-3 text-neutral-600 dark:text-neutral-300">
                    {it.stipend ?? "—"}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`rounded-full px-2 py-0.5 text-xs ${STATUS_BADGE[it.status] ?? STATUS_BADGE.found}`}
                      title={it.skip_reason ?? undefined}
                    >
                      {it.status}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    {it.url && (
                      <a
                        href={it.url}
                        target="_blank"
                        rel="noreferrer"
                        className="text-indigo-600 hover:underline"
                      >
                        Open ↗
                      </a>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
