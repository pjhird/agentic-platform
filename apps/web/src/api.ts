// Types mirror apps/api/src/agentic_api/main.py (RunRequest / RunOut).
export type Autonomy = "assisted" | "semi_autonomous" | "autonomous";

export interface ToolEvent {
  tool: string;
  arguments: Record<string, unknown>;
  approved: boolean;
  output: string;
}

export interface Run {
  run_id: string;
  status: string;
  autonomy: Autonomy;
  final_text: string;
  turns: number;
  tool_events: ToolEvent[];
  pending_approvals: { tool: string; arguments: Record<string, unknown> }[];
  usage: {
    input_tokens: number;
    output_tokens: number;
    cache_read_tokens: number;
    cache_write_tokens: number;
    model_calls: number;
    cost_usd: number | null;
  };
  created_at: number;
}

const BASE = import.meta.env.VITE_API_URL ?? "/api";

export async function createRun(prompt: string, autonomy: Autonomy): Promise<Run> {
  const res = await fetch(`${BASE}/runs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ prompt, autonomy }),
  });
  if (!res.ok) throw new Error(`API error ${res.status}: ${await res.text()}`);
  return res.json();
}
