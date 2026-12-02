import { dateLabel, money, pct } from "../format";
import type { BudgetItem, GoalInput, GoalTimeline, SavingsRate } from "../types";

interface Props {
  summary: SavingsRate;
  budget: BudgetItem[];
  goal: GoalInput;
  goalTimeline: GoalTimeline | null;
  currency: string | null;
  busy: boolean;
  onGoalChange: (goal: GoalInput) => void;
  onAnalyze: () => void;
}

function Kpi({ label, value, tone = "slate" }: { label: string; value: string; tone?: string }) {
  const tones: Record<string, string> = {
    slate: "text-slate-800",
    emerald: "text-emerald-600",
    rose: "text-rose-600",
    indigo: "text-indigo-600",
  };
  return (
    <div className="rounded-lg bg-slate-50 p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p className={`mt-1 text-xl font-bold ${tones[tone] ?? tones.slate}`}>{value}</p>
    </div>
  );
}

export default function SavingsBudgetGoal({
  summary,
  budget,
  goal,
  goalTimeline,
  currency,
  busy,
  onGoalChange,
  onAnalyze,
}: Props) {
  return (
    <div className="space-y-5">
      <section className="card">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">Overview</h2>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <Kpi label="Income" value={money(summary.income, currency)} tone="emerald" />
          <Kpi label="Expenses" value={money(summary.expense, currency)} tone="rose" />
          <Kpi label="Net" value={money(summary.net, currency)} tone={summary.net >= 0 ? "emerald" : "rose"} />
          <Kpi label="Savings rate" value={pct(summary.savings_rate)} tone="indigo" />
        </div>
      </section>

      <div className="grid gap-5 lg:grid-cols-2">
        <section className="card">
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">
            Suggested monthly budget
          </h2>
          {budget.length === 0 ? (
            <p className="py-8 text-center text-sm text-slate-500">No budget data.</p>
          ) : (
            <div className="overflow-auto rounded-lg border border-slate-200">
              <table className="min-w-full text-sm">
                <thead className="bg-slate-100 text-xs uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="px-3 py-2 text-left">Category</th>
                    <th className="px-3 py-2 text-right">Median</th>
                    <th className="px-3 py-2 text-right">Suggested</th>
                    <th className="px-3 py-2 text-right">Actual avg</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {budget.map((b) => (
                    <tr key={b.category} className={b.over_budget ? "bg-rose-50" : ""}>
                      <td className="px-3 py-2 font-medium text-slate-700">{b.category}</td>
                      <td className="px-3 py-2 text-right text-slate-600">{money(b.historical_median, currency)}</td>
                      <td className="px-3 py-2 text-right text-slate-600">{money(b.suggested_budget, currency)}</td>
                      <td className={`px-3 py-2 text-right font-medium ${b.over_budget ? "text-rose-600" : "text-emerald-600"}`}>
                        {money(b.actual, currency)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="card">
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">
            Savings goal planner
          </h2>
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label className="label">Goal amount</label>
              <input
                className="input"
                type="number"
                min={1}
                value={goal.goal_amount}
                onChange={(e) => onGoalChange({ ...goal, goal_amount: Number(e.target.value) })}
              />
            </div>
            <div>
              <label className="label">Current savings</label>
              <input
                className="input"
                type="number"
                min={0}
                value={goal.current_savings}
                onChange={(e) => onGoalChange({ ...goal, current_savings: Number(e.target.value) })}
              />
            </div>
            <div>
              <label className="label">Monthly target (optional)</label>
              <input
                className="input"
                type="number"
                min={0}
                placeholder="auto"
                value={goal.monthly_target ?? ""}
                onChange={(e) =>
                  onGoalChange({
                    ...goal,
                    monthly_target: e.target.value === "" ? null : Number(e.target.value),
                  })
                }
              />
            </div>
          </div>
          <button className="btn-primary mt-3" onClick={onAnalyze} disabled={busy || goal.goal_amount <= 0}>
            {busy ? "Calculating…" : "Calculate timeline"}
          </button>

          {goalTimeline && (
            <div className="mt-4 space-y-2 text-sm">
              <p className="text-slate-600">
                Remaining to save: <span className="font-semibold">{money(goalTimeline.remaining, currency)}</span>
              </p>
              {[
                ["At your observed savings rate", goalTimeline.observed_monthly_savings, goalTimeline.months_by_observed, goalTimeline.date_by_observed],
                ["At the suggested budget", goalTimeline.suggested_monthly_savings, goalTimeline.months_by_suggested, goalTimeline.date_by_suggested],
                ["At your monthly target", goalTimeline.target_monthly_savings, goalTimeline.months_by_target, goalTimeline.date_by_target],
              ].map(([label, monthly, months, date]) => (
                <div key={String(label)} className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2">
                  <div>
                    <p className="font-medium text-slate-700">{String(label)}</p>
                    <p className="text-xs text-slate-500">
                      {monthly == null ? "Not available" : `${money(Number(monthly), currency)} / month`}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="font-semibold text-indigo-700">
                      {months == null ? "—" : `${months} months`}
                    </p>
                    <p className="text-xs text-slate-500">{date == null ? "—" : dateLabel(String(date))}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
