import { useMemo, useState } from "react";
import { money } from "../format";
import type { ReviewedTransaction } from "../types";

interface Props {
  transactions: ReviewedTransaction[];
  categories: string[];
  currency: string | null;
  onEdit: (id: string, patch: Partial<ReviewedTransaction>) => void;
  onExport: () => void;
}

export default function TransactionTable({ transactions, categories, currency, onEdit, onExport }: Props) {
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("all");

  const filtered = useMemo(() => {
    const q = query.toLowerCase().trim();
    return transactions.filter((t) => {
      if (filter !== "all" && (t.category ?? "Other") !== filter) return false;
      if (!q) return true;
      return [t.date, t.description, t.payee, t.channel, t.category]
        .filter(Boolean)
        .some((v) => String(v).toLowerCase().includes(q));
    });
  }, [transactions, query, filter]);

  return (
    <section className="card">
      <div className="mb-4 flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
        <div>
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
            Review transactions
          </h2>
          <p className="text-xs text-slate-500">
            {transactions.length} rows · edit payee, channel, or category before analysis.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            className="input max-w-xs"
            placeholder="Search description, payee…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <select className="input max-w-[12rem]" value={filter} onChange={(e) => setFilter(e.target.value)}>
            <option value="all">All categories</option>
            {categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
          <button className="btn-secondary" onClick={onExport}>
            Export CSV
          </button>
        </div>
      </div>

      <div className="max-h-[28rem] overflow-auto rounded-lg border border-slate-200">
        <table className="min-w-full text-left text-sm">
          <thead className="sticky top-0 bg-slate-100 text-xs uppercase tracking-wide text-slate-500">
            <tr>
              <th className="px-3 py-2">Date</th>
              <th className="px-3 py-2">Description</th>
              <th className="px-3 py-2">Payee</th>
              <th className="px-3 py-2">Channel</th>
              <th className="px-3 py-2">Category</th>
              <th className="px-3 py-2 text-right">Amount</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {filtered.map((t) => (
              <tr key={t.id} className="hover:bg-slate-50">
                <td className="whitespace-nowrap px-3 py-2 text-slate-600">{t.date}</td>
                <td className="max-w-[16rem] truncate px-3 py-2 text-slate-700" title={t.description}>
                  {t.description}
                </td>
                <td className="px-3 py-2">
                  <div className="flex items-center gap-1">
                    <input
                      className="w-32 rounded border border-slate-200 px-2 py-1 text-sm"
                      value={t.payee ?? ""}
                      onChange={(e) => onEdit(t.id, { payee: e.target.value })}
                    />
                    {t.confidence !== null && t.confidence !== undefined && t.confidence < 0.6 && (
                      <span
                        title={`Low confidence: ${(t.confidence * 100).toFixed(0)}%`}
                        className="h-2 w-2 shrink-0 rounded-full bg-amber-400"
                      />
                    )}
                  </div>
                </td>
                <td className="px-3 py-2">
                  <input
                    className="w-28 rounded border border-slate-200 px-2 py-1 text-sm"
                    value={t.channel ?? ""}
                    onChange={(e) => onEdit(t.id, { channel: e.target.value })}
                  />
                </td>
                <td className="px-3 py-2">
                  <select
                    className="w-36 rounded border border-slate-200 px-2 py-1 text-sm"
                    value={t.category ?? "Other"}
                    onChange={(e) => onEdit(t.id, { category: e.target.value })}
                  >
                    {categories.map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </td>
                <td
                  className={`whitespace-nowrap px-3 py-2 text-right font-medium ${
                    t.amount < 0 ? "text-rose-600" : "text-emerald-600"
                  }`}
                >
                  {money(t.amount, currency)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {filtered.length === 0 && (
          <p className="p-6 text-center text-sm text-slate-500">No transactions match the filters.</p>
        )}
      </div>
    </section>
  );
}
