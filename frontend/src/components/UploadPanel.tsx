import { useRef, useState } from "react";

interface Props {
  onFile: (file: File) => void;
  onSample: () => void;
  busy: boolean;
}

export default function UploadPanel({ onFile, onSample, busy }: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  function pick(file: File | undefined) {
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".csv")) {
      alert("Please choose a CSV file.");
      return;
    }
    onFile(file);
  }

  return (
    <section className="card">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          pick(e.dataTransfer.files[0]);
        }}
        className={`flex flex-col items-center justify-center gap-3 rounded-lg border-2 border-dashed p-8 text-center transition ${
          dragging ? "border-indigo-500 bg-indigo-50" : "border-slate-300"
        }`}
      >
        <p className="text-sm font-medium text-slate-700">
          Drag a bank statement CSV here, or
        </p>
        <div className="flex flex-wrap items-center justify-center gap-2">
          <button className="btn-primary" disabled={busy} onClick={() => inputRef.current?.click()}>
            {busy ? "Working…" : "Upload CSV"}
          </button>
          <button className="btn-secondary" disabled={busy} onClick={onSample}>
            Use sample data
          </button>
        </div>
        <p className="text-xs text-slate-500">
          Statement header + transaction table. Amounts and balances never leave your machine for extraction.
        </p>
        <input
          ref={inputRef}
          type="file"
          accept=".csv,text/csv"
          className="hidden"
          onChange={(e) => pick(e.target.files?.[0])}
        />
      </div>
    </section>
  );
}
