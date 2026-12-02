export function money(value: number, currency?: string | null): string {
  const code = (currency || "USD").toUpperCase().slice(0, 3) || "USD";
  try {
    return new Intl.NumberFormat(undefined, {
      style: "currency",
      currency: code,
      maximumFractionDigits: 2,
    }).format(value);
  } catch {
    return `${code} ${value.toFixed(2)}`;
  }
}

export function pct(value: number | null): string {
  return value === null || Number.isNaN(value) ? "—" : `${(value * 100).toFixed(1)}%`;
}

export function dateLabel(value: string | null): string {
  if (!value) return "—";
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? value : d.toLocaleDateString();
}
