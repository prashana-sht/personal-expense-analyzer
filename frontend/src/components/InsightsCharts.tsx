import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { money } from "../format";
import type { CategorySummary, MonthSummary } from "../types";

const COLORS = [
  "#6366f1", "#f97316", "#10b981", "#ef4444", "#3b82f6",
  "#a855f7", "#eab308", "#ec4899", "#14b8a6", "#f59e0b",
  "#8b5cf6", "#22c55e", "#0ea5e9", "#f43f5e", "#64748b",
];

interface Props {
  byCategory: CategorySummary[];
  byMonth: MonthSummary[];
  currency: string | null;
}

export default function InsightsCharts({ byCategory, byMonth, currency }: Props) {
  return (
    <div className="grid gap-5 lg:grid-cols-2">
      <section className="card">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">
          Spending by category
        </h2>
        {byCategory.length === 0 ? (
          <p className="py-10 text-center text-sm text-slate-500">No expenses to chart.</p>
        ) : (
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={byCategory}
                  dataKey="total"
                  nameKey="category"
                  innerRadius={55}
                  outerRadius={95}
                  paddingAngle={2}
                >
                  {byCategory.map((entry, i) => (
                    <Cell key={entry.category} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(v: number) => money(v, currency)} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        )}
      </section>

      <section className="card">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">
          Income vs expenses by month
        </h2>
        {byMonth.length === 0 ? (
          <p className="py-10 text-center text-sm text-slate-500">No monthly data.</p>
        ) : (
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={byMonth}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="month" fontSize={12} />
                <YAxis fontSize={12} />
                <Tooltip formatter={(v: number) => money(v, currency)} />
                <Legend />
                <Bar dataKey="income" name="Income" fill="#10b981" radius={[4, 4, 0, 0]} />
                <Bar dataKey="expense" name="Expense" fill="#f43f5e" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </section>
    </div>
  );
}
