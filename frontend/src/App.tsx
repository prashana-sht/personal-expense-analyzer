import { useEffect, useMemo, useState, type FormEvent } from "react";
import {
  analyzeStatement,
  askAboutAnalysis,
  extractMetadata,
  getCategories,
  getSampleFile,
  parseStatement,
} from "./api/client";
import InsightsCharts from "./components/InsightsCharts";
import RecurringUnusualPanel from "./components/RecurringUnusualPanel";
import SavingsBudgetGoal from "./components/SavingsBudgetGoal";
import StatementSummary from "./components/StatementSummary";
import TransactionTable from "./components/TransactionTable";
import UploadPanel from "./components/UploadPanel";
import type {
  AnalyzeResponse,
  GoalInput,
  ParseResponse,
  ReviewedTransaction,
  Transaction,
} from "./types";

type Busy = "parse" | "extract" | "analyze" | "ask" | null;

const DEFAULT_GOAL: GoalInput = { goal_amount: 10000, current_savings: 0, monthly_target: null };
const DEFAULT_PROMPT = `You extract transaction metadata.
Return ONLY JSON: {"extractions":[{"id":"...","payee":"...","channel":"...","category":"...","confidence":0.0}]}
Rules:
- Use only the provided cleaned descriptions. Do not guess amounts or balances.
- category must be one of the fixed list provided.
- payee: merchant/person/entity name, short.
- channel: one of Card, Bank Transfer, Cash, Direct Debit, Online, Mobile, Check, Other.
- confidence: 0 to 1.`;

export default function App() {
  const [parsed, setParsed] = useState<ParseResponse | null>(null);
  const [transactions, setTransactions] = useState<ReviewedTransaction[]>([]);
  const [analysis, setAnalysis] = useState<AnalyzeResponse | null>(null);
  const [categories, setCategories] = useState<string[]>([]);
  const [goal, setGoal] = useState<GoalInput>(DEFAULT_GOAL);
  const [systemPrompt, setSystemPrompt] = useState(DEFAULT_PROMPT);
  const [busy, setBusy] = useState<Busy>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [dirty, setDirty] = useState(false);
  const [extracted, setExtracted] = useState(false);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<string | null>(null);

  useEffect(() => {
    getCategories().then(setCategories).catch(() => setCategories([]));
  }, []);

  const currency = parsed?.header.currency ?? "NPR";

  const reviewable = useMemo(
    () =>
      transactions.map((t) => ({
        ...t,
        payee: t.payee ?? "",
        channel: t.channel ?? "",
        category: t.category ?? "Other",
      })),
    [transactions],
  );

  function toReviewed(txs: Transaction[]): ReviewedTransaction[] {
    return txs.map((t) => ({ ...t, payee: "", channel: "", category: "Other", confidence: null }));
  }

  async function loadFile(file: File) {
    setError(null);
    setNotice(null);
    setBusy("parse");
    try {
      const res = await parseStatement(file);
      setParsed(res);
      setTransactions(toReviewed(res.transactions));
      setAnalysis(null);
      setAnswer(null);
      setDirty(false);
      setExtracted(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(null);
    }
  }

  async function loadSample() {
    setError(null);
    setBusy("parse");
    try {
      const file = await getSampleFile();
      await loadFile(file);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      setBusy(null);
    }
  }

  async function runExtract() {
    if (!systemPrompt.trim() || transactions.length === 0) return;
    setError(null);
    setNotice(null);
    setBusy("extract");
    try {
      const res = await extractMetadata(
        transactions.map((t) => ({ id: t.id, description: t.description })),
        systemPrompt,
      );
      const byId = new Map(res.extractions.map((e) => [e.id, e]));
      setTransactions((prev) =>
        prev.map((t) => {
          const e = byId.get(t.id);
          return e
            ? { ...t, payee: e.payee, channel: e.channel, category: e.category, confidence: e.confidence }
            : t;
        }),
      );
      setExtracted(true);
      setDirty(false);
      setAnalysis(null);
      if (res.extractions.length > 0 && res.extractions.every((e) => e.payee === "Unknown")) {
        setNotice(
          "Extraction returned no merchant names (LLM may not be configured). You can still edit rows manually and analyze.",
        );
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(null);
    }
  }

  async function runAnalysis(nextGoal: GoalInput = goal, txs = reviewable) {
    if (txs.length === 0) return;
    setError(null);
    setBusy("analyze");
    try {
      const res = await analyzeStatement(txs, nextGoal.goal_amount > 0 ? nextGoal : null);
      setAnalysis(res);
      setAnswer(null);
      setDirty(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(null);
    }
  }

  async function startAnalysis() {
    await runAnalysis();
  }

  async function askQuestion(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!analysis || !question.trim()) return;
    setError(null);
    setAnswer(null);
    setBusy("ask");
    try {
      const res = await askAboutAnalysis(question.trim(), currency, analysis);
      setAnswer(res.answer);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(null);
    }
  }

  function handleGoalChange(next: GoalInput) {
    setGoal(next);
  }

  function editTransaction(id: string, patch: Partial<ReviewedTransaction>) {
    setTransactions((prev) => prev.map((t) => (t.id === id ? { ...t, ...patch } : t)));
    setDirty(true);
  }

  function exportCsv() {
    const header = ["date", "description", "payee", "channel", "category", "amount", "balance"];
    const escape = (v: unknown) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const rows = reviewable.map((t) =>
      [t.date, t.description, t.payee, t.channel, t.category, t.amount, t.balance ?? ""]
        .map(escape)
        .join(","),
    );
    const blob = new Blob([[header.join(","), ...rows].join("\n")], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "reviewed_transactions.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  const hasData = parsed !== null;
  const canExtract = reviewable.length > 0 && systemPrompt.trim().length > 0 && busy === null;
  const canAnalyze = reviewable.length > 0 && extracted && busy === null;

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-6 py-4">
          <div>
            <h1 className="text-lg font-bold text-slate-900">Personal Expense Analyzer</h1>
            <p className="text-xs text-slate-500">
              Local CSV analysis · LLM extracts payee, channel, category from cleaned descriptions only.
            </p>
          </div>
          <div className="flex items-center gap-2">
            {hasData && dirty && <span className="text-xs font-medium text-amber-600">Unreviewed edits</span>}
            {hasData && (
              <button className="btn-primary" onClick={startAnalysis} disabled={!canAnalyze}>
                {busy === "analyze" ? "Analyzing…" : "Recalculate analysis"}
              </button>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-5 px-6 py-6">
        {error && (
          <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800">
            {error}
          </div>
        )}

        {notice && (
          <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
            {notice}
          </div>
        )}

        {!hasData ? (
          <>
            <section className="card bg-gradient-to-br from-indigo-50 to-white">
              <h2 className="text-xl font-bold text-slate-900">Understand where your money goes</h2>
              <p className="mt-1 max-w-2xl text-sm text-slate-600">
                Upload a bank statement CSV. The app reads the header and transaction table, extracts
                merchant metadata with an LLM, then shows category trends, recurring charges, unusual
                spending, a suggested budget, and a savings-goal timeline.
              </p>
            </section>
            <UploadPanel onFile={loadFile} onSample={loadSample} busy={busy !== null} />
          </>
        ) : (
          <>
            <StatementSummary
              header={parsed.header}
              count={parsed.transactions.length}
              warnings={parsed.warnings}
            />

            <section className="card">
              <div className="mb-2 flex items-center justify-between gap-3">
                <div>
                  <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">System prompt</h2>
                  <p className="text-xs text-slate-500">Edit the extraction instructions, then run extraction.</p>
                </div>
                <button className="btn-primary" onClick={runExtract} disabled={!canExtract}>
                  {busy === "extract" ? "Extracting…" : extracted ? "Re-run extraction" : "Extract metadata"}
                </button>
              </div>
              <textarea
                className="input min-h-[10rem] font-mono text-xs"
                value={systemPrompt}
                onChange={(e) => setSystemPrompt(e.target.value)}
                placeholder="Enter the system prompt for extraction…"
              />
            </section>

            <TransactionTable
              transactions={reviewable}
              categories={categories}
              currency={currency}
              onEdit={editTransaction}
              onExport={exportCsv}
            />

            {!extracted && busy !== "extract" && (
              <p className="text-center text-sm text-slate-500">
                Enter a system prompt and click “Extract metadata” to see results.
              </p>
            )}

            {extracted && !analysis && busy !== "analyze" && (
              <div className="card flex flex-col items-center gap-2 py-8 text-center">
                <p className="text-sm text-slate-600">
                  Review the extracted fields, then generate your insights.
                </p>
                <button className="btn-primary" onClick={startAnalysis} disabled={!canAnalyze}>
                  Analyze spending
                </button>
              </div>
            )}

            {analysis && (
              <>
                <section className="card">
                  <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
                    Ask about your statement
                  </h2>
                  <form className="mt-3 flex flex-col gap-2 sm:flex-row" onSubmit={askQuestion}>
                    <input
                      className="input flex-1"
                      value={question}
                      onChange={(e) => setQuestion(e.target.value)}
                      placeholder="What is my total expense?"
                      aria-label="Ask a question about your statement"
                    />
                    <button className="btn-primary" type="submit" disabled={busy !== null || !question.trim()}>
                      {busy === "ask" ? "Asking…" : "Ask"}
                    </button>
                  </form>
                  {answer && <p className="mt-3 text-sm text-slate-700">{answer}</p>}
                </section>
                <InsightsCharts
                  byCategory={analysis.by_category}
                  byMonth={analysis.by_month}
                  currency={currency}
                />
                <RecurringUnusualPanel
                  recurring={analysis.recurring}
                  unusual={analysis.unusual}
                  currency={currency}
                />
                <SavingsBudgetGoal
                  summary={analysis.summary}
                  budget={analysis.budget}
                  goal={goal}
                  goalTimeline={analysis.goal_timeline}
                  currency={currency}
                  busy={busy === "analyze"}
                  onGoalChange={handleGoalChange}
                  onAnalyze={() => runAnalysis()}
                />
              </>
            )}
          </>
        )}
      </main>

      <footer className="mx-auto max-w-6xl px-6 pb-8 text-xs text-slate-400">
        Backend: FastAPI · Frontend: React + Vite. Extraction uses cleaned descriptions; asking a question sends aggregate summaries to Groq.
      </footer>
    </div>
  );
}
