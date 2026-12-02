import { dateLabel, money } from "../format";
import type { RecurringPayment, UnusualTransaction } from "../types";

interface Props {
  recurring: RecurringPayment[];
  unusual: UnusualTransaction[];
  currency: string | null;
}

export default function RecurringUnusualPanel({ recurring, unusual, currency }: Props) {
  return (
    <div className="grid gap-5 lg:grid-cols-2">
      <section className="card">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">
          Recurring payments
        </h2>
        {recurring.length === 0 ? (
          <p className="py-8 text-center text-sm text-slate-500">No recurring payments detected.</p>
        ) : (
          <ul className="space-y-3">
            {recurring.map((r) => (
              <li key={`${r.payee}-${r.category}`} className="rounded-lg border border-slate-200 p-3">
                <div className="flex items-center justify-between gap-2">
                  <p className="font-medium text-slate-800">{r.payee}</p>
                  <span className="rounded-full bg-indigo-50 px-2 py-0.5 text-xs font-semibold text-indigo-700">
                    {r.cadence}
                  </span>
                </div>
                <p className="text-sm text-slate-600">
                  {r.category} · {money(r.average_amount, currency)} avg · {r.occurrences} times
                </p>
                <p className="text-xs text-slate-500">
                  Next expected: {dateLabel(r.next_expected_date)}
                </p>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="card">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">
          Unusual transactions
        </h2>
        {unusual.length === 0 ? (
          <p className="py-8 text-center text-sm text-slate-500">Nothing unusual detected.</p>
        ) : (
          <ul className="space-y-3">
            {unusual.map((u) => (
              <li key={u.id} className="rounded-lg border border-rose-200 bg-rose-50 p-3">
                <div className="flex items-center justify-between gap-2">
                  <p className="font-medium text-slate-800">{u.payee || u.description}</p>
                  <p className="font-semibold text-rose-700">{money(u.amount, currency)}</p>
                </div>
                <p className="text-xs text-slate-600">
                  {u.date} · {u.category ?? "Other"}
                </p>
                <p className="mt-1 text-xs text-rose-700">{u.reason}</p>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
