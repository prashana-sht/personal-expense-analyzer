import type { StatementHeader } from "../types";

interface Props {
  header: StatementHeader;
  count: number;
}

export default function StatementSummary({ header, count }: Props) {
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
    </section>
  );
}
