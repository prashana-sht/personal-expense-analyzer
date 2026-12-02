import type { StatementHeader } from "../types";

interface Props {
  header: StatementHeader;
  count: number;
  warnings: string[];
}

export default function StatementSummary({ header, count, warnings }: Props) {
  const fields = [
    { label: "Account", value: header.account },
    { label: "Period", value: header.period },
    { label: "Currency", value: header.currency },
    { label: "Transactions", value: String(count) },
  ];

  return (
    <section className="card">
      <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">
        Statement summary
      </h2>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        {fields.map((f) => (
          <div key={f.label} className="rounded-lg bg-slate-50 p-3">
            <p className="text-xs text-slate-500">{f.label}</p>
            <p className="truncate text-sm font-semibold text-slate-800">{f.value ?? "—"}</p>
          </div>
        ))}
      </div>
      {warnings.length > 0 && (
        <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
          <p className="font-semibold">Parse warnings</p>
          <ul className="mt-1 list-inside list-disc space-y-0.5">
            {warnings.map((w, i) => (
              <li key={i}>{w}</li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
