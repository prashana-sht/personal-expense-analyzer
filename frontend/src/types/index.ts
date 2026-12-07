export interface StatementHeader {
  account: string | null;
  period: string | null;
  currency: string | null;
  raw: Record<string, string>;
}

export type TxType = "income" | "expense" | "unknown";

export interface Transaction {
  id: string;
  date: string;
  description: string;
  amount: number;
  balance?: number | null;
  type: TxType;
  raw: Record<string, unknown>;
}

export interface ReviewedTransaction extends Transaction {
  payee?: string | null;
  channel?: string | null;
  category?: string | null;
  confidence?: number | null;
}

export interface ParseResponse {
  header: StatementHeader;
  transactions: Transaction[];
  warnings: string[];
}

export interface Extraction {
  id: string;
  payee: string;
  channel: string;
  category: string;
  confidence: number | null;
}

export interface ExtractResponse {
  extractions: Extraction[];
}

export interface CategorySummary {
  category: string;
  total: number;
  count: number;
  share: number;
}

export interface MonthSummary {
  month: string;
  income: number;
  expense: number;
  net: number;
}

export interface RecurringPayment {
  payee: string;
  category: string;
  average_amount: number;
  cadence: string;
  occurrences: number;
  next_expected_date: string | null;
  reason: string;
}

export interface UnusualTransaction {
  id: string;
  date: string;
  description: string;
  amount: number;
  payee: string | null;
  category: string | null;
  reason: string;
}

export interface SavingsRate {
  income: number;
  expense: number;
  net: number;
  savings_rate: number | null;
}

export interface BudgetItem {
  category: string;
  historical_median: number;
  suggested_budget: number;
  actual: number;
  over_budget: boolean;
}

export interface GoalTimeline {
  goal_amount: number;
  current_savings: number;
  remaining: number;
  observed_monthly_savings: number | null;
  suggested_monthly_savings: number | null;
  target_monthly_savings: number | null;
  months_by_observed: number | null;
  months_by_suggested: number | null;
  months_by_target: number | null;
  date_by_observed: string | null;
  date_by_suggested: string | null;
  date_by_target: string | null;
}

export interface AnalyzeResponse {
  summary: SavingsRate;
  by_category: CategorySummary[];
  by_month: MonthSummary[];
  recurring: RecurringPayment[];
  unusual: UnusualTransaction[];
  budget: BudgetItem[];
  goal_timeline: GoalTimeline | null;
}

export interface AskResponse {
  answer: string;
}

export interface GoalInput {
  goal_amount: number;
  current_savings: number;
  monthly_target?: number | null;
}
