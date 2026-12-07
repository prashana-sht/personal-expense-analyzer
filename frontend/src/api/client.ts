import type {
  AnalyzeResponse,
  AskResponse,
  ExtractResponse,
  GoalInput,
  ParseResponse,
  ReviewedTransaction,
} from "../types";

const BASE = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000/api/v1";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, init);
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body?.detail ?? detail;
    } catch {
      /* non-JSON error */
    }
    throw new Error(`${res.status} ${detail}`);
  }
  return (await res.json()) as T;
}

export async function parseStatement(file: File): Promise<ParseResponse> {
  const form = new FormData();
  form.append("file", file);
  return request<ParseResponse>("/statements/parse", { method: "POST", body: form });
}

export async function getSampleFile(): Promise<File> {
  const res = await fetch(`${BASE}/sample`);
  if (!res.ok) throw new Error(`Could not load sample (${res.status})`);
  const blob = await res.blob();
  return new File([blob], "sample_statement.csv", { type: "text/csv" });
}

export async function extractMetadata(
  transactions: { id: string; description: string }[],
  systemPrompt: string,
): Promise<ExtractResponse> {
  return request<ExtractResponse>("/statements/extract", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ transactions, system_prompt: systemPrompt }),
  });
}

export async function analyzeStatement(
  transactions: ReviewedTransaction[],
  goal?: GoalInput | null,
): Promise<AnalyzeResponse> {
  return request<AnalyzeResponse>("/statements/analyze", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ transactions, goal: goal ?? null }),
  });
}

export async function askAboutAnalysis(
  question: string,
  currency: string,
  analysis: AnalyzeResponse,
): Promise<AskResponse> {
  return request<AskResponse>("/statements/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, currency, analysis }),
  });
}

export async function getCategories(): Promise<string[]> {
  return request<string[]>("/categories");
}
