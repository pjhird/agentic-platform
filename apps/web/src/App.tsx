import { useState } from "react";
import { createRun, type Autonomy, type Run } from "./api";

const LEVELS: { value: Autonomy; label: string }[] = [
  { value: "assisted", label: "Assisted: every tool call needs approval" },
  { value: "semi_autonomous", label: "Semi-autonomous: writes need approval" },
  { value: "autonomous", label: "Autonomous: no approvals, bounded by budgets" },
];

export function App() {
  const [prompt, setPrompt] = useState("What is 17 * 23? Save the answer as a note.");
  const [autonomy, setAutonomy] = useState<Autonomy>("semi_autonomous");
  const [run, setRun] = useState<Run | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      setRun(await createRun(prompt, autonomy));
    } catch (err) {
      setError(String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <main style={{ maxWidth: 760, margin: "2rem auto", fontFamily: "system-ui, sans-serif" }}>
      <h1>agentic-platform</h1>
      <form onSubmit={submit} style={{ display: "grid", gap: "0.75rem" }}>
        <textarea rows={4} value={prompt} onChange={(e) => setPrompt(e.target.value)} />
        <select value={autonomy} onChange={(e) => setAutonomy(e.target.value as Autonomy)}>
          {LEVELS.map((l) => (
            <option key={l.value} value={l.value}>
              {l.label}
            </option>
          ))}
        </select>
        <button type="submit" disabled={busy || !prompt.trim()}>
          {busy ? "Running…" : "Run agent"}
        </button>
      </form>

      {error && <p style={{ color: "crimson" }}>{error}</p>}

      {run && (
        <section>
          <h2>
            {run.status} · {run.turns} turn(s)
          </h2>
          <p style={{ color: "#555" }}>
            {run.usage.input_tokens + run.usage.cache_read_tokens} input /{" "}
            {run.usage.output_tokens} output tokens
            {run.usage.cost_usd !== null && ` · ~$${run.usage.cost_usd.toFixed(4)}`}
          </p>
          <p style={{ whiteSpace: "pre-wrap" }}>{run.final_text}</p>
          {run.tool_events.length > 0 && (
            <ul>
              {run.tool_events.map((t, i) => (
                <li key={i}>
                  {t.approved ? "✓" : "✗"} <code>{t.tool}</code> {JSON.stringify(t.arguments)} →{" "}
                  {t.output}
                </li>
              ))}
            </ul>
          )}
          {run.pending_approvals.length > 0 && (
            <p>
              Waiting for approval:{" "}
              {run.pending_approvals.map((p) => p.tool).join(", ")}
            </p>
          )}
        </section>
      )}
    </main>
  );
}
