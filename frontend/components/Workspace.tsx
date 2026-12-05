"use client";
import { useEffect, useRef, useState } from "react";
import { api, type Project } from "@/lib/api";
import { streamChat, type Analysis, type PlanStepInfo, type TaskStatus } from "@/lib/chat";

interface Msg { role: "user" | "assistant"; content: string; analysis?: Analysis; steps?: PlanStepInfo[] }

const STATUS_STYLE: Record<TaskStatus, string> = {
  pending: "text-dim", running: "text-ember", retrying: "text-ember", succeeded: "text-oxide",
  failed: "text-ember", unavailable: "text-dim", skipped: "text-dim",
};

export function Workspace({
  project,
  llmReady,
  initialConversationId,
}: {
  project: Project;
  llmReady: boolean;
  initialConversationId: string | null;
}) {
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const conversationId = useRef<string | null>(initialConversationId);
  const [sessionExpiresAt, setSessionExpiresAt] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    void Promise.all([
      api.currentSession(),
      initialConversationId ? api.listMessages(initialConversationId) : Promise.resolve([]),
    ]).then(([session, history]) => {
      if (!alive) return;
      setSessionExpiresAt(session.expires_at);
      setMessages(history.map((message) => ({
        role: message.role === "user" ? "user" : "assistant",
        content: message.content,
      })));
    }).catch(() => {
      if (alive) setSessionExpiresAt(null);
    });
    return () => { alive = false; };
  }, [initialConversationId]);

  const patchLast = (fn: (m: Msg) => Msg) =>
    setMessages((prev) => prev.map((m, i) => (i === prev.length - 1 ? fn(m) : m)));

  const patchStep = (id: string, patch: Partial<PlanStepInfo>) =>
    patchLast((m) => ({ ...m, steps: m.steps?.map((st) => (st.id === id ? { ...st, ...patch } : st)) }));

  const send = async (e: React.FormEvent) => {
    e.preventDefault();
    const text = input.trim();
    if (!project || !text || busy) return;
    setInput(""); setError(null); setBusy(true);
    setMessages((m) => [...m, { role: "user", content: text }, { role: "assistant", content: "" }]);
    try {
      await streamChat({ project_id: project.id, conversation_id: conversationId.current, message: text }, (ev) => {
        switch (ev.event) {
          case "conversation": conversationId.current = ev.data.conversation_id; break;
          case "status": setStatus(ev.data.message); break;
          case "analysis": patchLast((m) => ({ ...m, analysis: ev.data })); break;
          case "plan": patchLast((m) => ({ ...m, steps: ev.data.steps })); break;
          case "task_started": patchStep(ev.data.id, { status: "running" }); break;
          case "task_retrying": patchStep(ev.data.id, { status: "retrying", note: ev.data.message ?? undefined }); break;
          case "task_finished": patchStep(ev.data.id, { status: ev.data.status, note: ev.data.message ?? ev.data.summary }); break;
          case "run_completed": break;
          case "token": patchLast((m) => ({ ...m, content: m.content + ev.data.text })); break;
          case "error": setError(ev.data.message); break;
          case "done": break;
        }
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not reach the server.");
    } finally {
      setBusy(false); setStatus(null);
      setMessages((prev) => prev.filter((m) => m.role === "user" || m.content));
    }
  };

  const canChat = Boolean(project) && llmReady;
  return (
    <main className="flex min-w-0 flex-1 flex-col">
      <header className="border-b border-seam px-6 py-4">
        <h1 className="font-display text-xl font-medium">{project?.name ?? "No project selected"}</h1>
        <p className="text-sm text-dim">
          {project ? `Type: ${project.project_type}` : "Create or choose a project to start."}
          {sessionExpiresAt && ` · Session expires ${new Date(sessionExpiresAt).toLocaleTimeString()}`}
        </p>
      </header>

      <section className="flex-1 space-y-4 overflow-y-auto px-6 py-6" aria-live="polite">
        {messages.length === 0 && (
          <p className="max-w-xl font-display text-3xl leading-tight">Tell it what you need. It builds it.</p>
        )}
        {!llmReady && (
          <p className="max-w-md text-sm text-dim">
            No language model is connected. Set <code className="text-oxide">LLM_PROVIDER</code> and{" "}
            <code className="text-oxide">LLM_API_KEY</code> in <code className="text-oxide">.env</code>, then restart the backend.
          </p>
        )}
        {sessionExpiresAt && Date.parse(sessionExpiresAt) - Date.now() < 15 * 60 * 1000 && (
          <p role="status" className="text-sm text-ember">Your project session will expire soon. Sign out and sign in again to renew it.</p>
        )}
        {messages.map((m, i) => (
          <div key={i} className={m.role === "user" ? "ml-auto max-w-xl rounded bg-seam px-4 py-3 text-sm" : "max-w-2xl text-sm"}>
            <p className="whitespace-pre-wrap">{m.content}</p>
            {(m.steps ?? []).length > 0 && (
              <ul className="mt-3 space-y-1 border-l-2 border-ember pl-3" aria-label="Task progress">
                {m.steps?.map((t) => (
                  <li key={t.id} className="text-dim">
                    <span className="text-oxide">{t.kind}</span> {t.title}{" "}
                    <span className={STATUS_STYLE[t.status]}>[{t.status}]</span>
                    {t.note && <span className="block text-xs">{t.note}</span>}
                  </li>
                ))}
              </ul>
            )}
          </div>
        ))}
        {status && <p className="text-sm text-dim"><span className="core mr-2 inline-block h-2 w-2 rounded-full bg-ember" />{status}</p>}
        {error && <p role="alert" className="text-sm text-ember">{error}</p>}
      </section>

      <form onSubmit={send} className="border-t border-seam p-4">
        <label htmlFor="msg" className="sr-only">Message</label>
        <textarea id="msg" rows={2} value={input} disabled={!canChat || busy}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); e.currentTarget.form?.requestSubmit(); } }}
          placeholder={!project ? "Select a project first" : !llmReady ? "Connect a language model to chat" : "Describe what you want to build"}
          className="w-full resize-none rounded border border-seam bg-plate px-3 py-2 text-sm placeholder:text-dim disabled:opacity-60" />
      </form>
    </main>
  );
}
