"use client";

import { useEffect, useState } from "react";
import { api, ApiRequestError } from "@/lib/api";
import { Sidebar } from "@/components/Sidebar";
import { Workspace } from "@/components/Workspace";
import { OutputPanel } from "@/components/OutputPanel";
import { SignIn } from "@/components/SignIn";
import { useProjectSession } from "@/lib/project-session";

export default function Home() {
  const { project, loading, error: sessionError, signOut } = useProjectSession();
  const [llmReady, setLlmReady] = useState(false);
  const [statusError, setStatusError] = useState<string | null>(null);
  const [conversationId, setConversationId] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    void api.health()
      .then((health) => {
        if (!alive) return;
        setLlmReady(health.llm_configured);
        setStatusError(null);
      })
      .catch((cause: unknown) => {
        if (!alive) return;
        const message = cause instanceof Error ? cause.message : "Cannot reach the backend.";
        if (cause instanceof ApiRequestError && cause.status === 503) setStatusError(message);
        else setStatusError(message);
      });
    return () => { alive = false; };
  }, []);

  if (loading) {
    return <main className="grid min-h-screen place-items-center text-dim">Checking project session...</main>;
  }
  if (!project) return <SignIn />;

  return (
    <div className="flex h-screen">
      <Sidebar
        project={project}
        error={sessionError ?? statusError}
        onSignOut={() => { void signOut(); }}
        onSelectConversation={setConversationId}
      />
      <Workspace key={`${project.id}:${conversationId ?? "new"}`} project={project} llmReady={llmReady}
        initialConversationId={conversationId} />
      <OutputPanel />
    </div>
  );
}
