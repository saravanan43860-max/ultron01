import { ApiRequestError } from "@/lib/api";

export interface PlannedTask {
  id: string; kind: string; title: string;
  requirements: string[]; parameters: Record<string, string>; depends_on: string[];
}
export interface Analysis {
  intent: string; summary: string; tasks: PlannedTask[];
  needs_clarification: boolean; clarification_question: string | null; project_type_hint: string | null;
}
export type TaskStatus = "pending" | "running" | "retrying" | "succeeded" | "failed" | "unavailable" | "skipped";
export interface PlanStepInfo {
  id: string; kind: string; title: string; tool: string; depends_on: string[]; status: TaskStatus; note?: string;
}
export interface RunSummary { run_id: string; total: number; succeeded: number; failed: number; unavailable: number; skipped: number }

export type ChatEvent =
  | { event: "conversation"; data: { conversation_id: string; new: boolean } }
  | { event: "status"; data: { message: string } }
  | { event: "analysis"; data: Analysis }
  | { event: "plan"; data: { run_id: string; steps: PlanStepInfo[] } }
  | { event: "task_started"; data: { id: string; tool: string } }
  | { event: "task_retrying"; data: { id: string; attempt: number; message: string | null } }
  | { event: "task_finished"; data: { id: string; status: TaskStatus; summary: string; message: string | null } }
  | { event: "run_completed"; data: RunSummary }
  | { event: "token"; data: { text: string } }
  | { event: "done"; data: { message_id: string; conversation_id: string } }
  | { event: "error"; data: { error_code: string; message: string; retryable: boolean } };

export interface ChatBody { project_id: string; conversation_id: string | null; message: string }

/** POST /api/chat/stream and dispatch each server-sent event. Throws on non-stream (HTTP) errors. */
export async function streamChat(body: ChatBody, onEvent: (e: ChatEvent) => void, signal?: AbortSignal): Promise<void> {
  const res = await fetch("/api/chat/stream", {
    method: "POST",
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  if (!res.ok || !res.body) {
    const err = (await res.json().catch(() => null)) as { message?: string; error_code?: string } | null;
    if (res.status === 401) window.dispatchEvent(new Event("ultron:session-expired"));
    throw new ApiRequestError(
      err?.message ?? `Request failed (${res.status})`,
      res.status,
      err?.error_code ?? "HTTP_ERROR",
    );
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buf = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    let idx = buf.indexOf("\n\n");
    while (idx >= 0) {
      const block = buf.slice(0, idx);
      buf = buf.slice(idx + 2);
      const [head, data] = block.split("\n");
      if (head && data) {
        onEvent({ event: head.replace("event: ", ""), data: JSON.parse(data.replace("data: ", "")) } as ChatEvent);
      }
      idx = buf.indexOf("\n\n");
    }
  }
}
