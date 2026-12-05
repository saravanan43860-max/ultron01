"use client";

import { useEffect, useState } from "react";
import { api, ApiRequestError, type Project } from "@/lib/api";

interface Conversation { id: string; project_id: string; title: string; created_at: string }
interface Artifact { id: string; project_id: string; name: string; artifact_type: string; location: string }

interface Props {
  project: Project;
  error: string | null;
  onSignOut: () => void;
  onSelectConversation: (id: string | null) => void;
}

export function Sidebar({ project, error, onSignOut, onSelectConversation }: Props) {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [artifacts, setArtifacts] = useState<Artifact[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [artifactDetails, setArtifactDetails] = useState<Record<string, string>>({});

  useEffect(() => {
    let alive = true;
    void Promise.all([api.listConversations(project.id), api.listArtifacts(project.id)])
      .then(([conversationList, artifactList]) => {
        if (!alive) return;
        setConversations(conversationList);
        setArtifacts(artifactList);
        setLoadError(null);
      })
      .catch((cause: unknown) => {
        if (!alive) return;
        if (cause instanceof ApiRequestError && cause.status === 401) return;
        setLoadError(cause instanceof Error ? cause.message : "Could not load project resources.");
      });
    return () => { alive = false; };
  }, [project.id]);

  return (
    <aside className="flex w-64 shrink-0 flex-col border-r border-seam bg-plate">
      <div className="flex items-center gap-2 px-4 py-4">
        <span className="core h-2.5 w-2.5 rounded-full bg-ember" aria-hidden />
        <span className="font-display text-lg font-bold tracking-wide">ULTRON_01</span>
      </div>
      <section className="px-4 pb-4">
        <h2 className="truncate font-medium">{project.name}</h2>
        <p className="truncate text-xs text-dim">{project.id}</p>
        <button onClick={onSignOut} className="mt-3 w-full rounded border border-seam px-3 py-2 text-sm hover:bg-seam">
          Switch project / sign out
        </button>
        <button onClick={() => onSelectConversation(null)}
          className="mt-2 w-full rounded bg-ember px-3 py-2 text-sm font-medium text-hull hover:brightness-110">
          New conversation
        </button>
      </section>
      {error && <p role="alert" className="px-4 pb-2 text-xs text-ember">{error}</p>}
      {loadError && <p role="alert" className="px-4 pb-2 text-xs text-ember">{loadError}</p>}
      <section className="border-t border-seam px-3 py-3">
        <h3 className="px-2 pb-2 text-xs uppercase tracking-wide text-dim">Conversations</h3>
        {conversations.length === 0 && <p className="px-2 text-xs text-dim">No saved conversations.</p>}
        <ul className="space-y-1">
          {conversations.map((conversation) => (
            <li key={conversation.id}>
              <button onClick={() => onSelectConversation(conversation.id)}
                className="w-full truncate rounded px-2 py-1 text-left text-sm text-dim hover:bg-seam"
                title={conversation.title}>{conversation.title}</button>
            </li>
          ))}
        </ul>
      </section>
      <section className="border-t border-seam px-3 py-3">
        <h3 className="px-2 pb-2 text-xs uppercase tracking-wide text-dim">Registered artifacts</h3>
        {artifacts.length === 0 && <p className="px-2 text-xs text-dim">No registered artifacts.</p>}
        <ul className="space-y-1">
          {artifacts.map((artifact) => (
            <li key={artifact.id} className="rounded px-2 py-1 text-sm text-dim">
              <button
                onClick={() => {
                  void api.latestArtifactVersion(project.id, artifact.id)
                    .then((version) => {
                      const latest = version as { version_number?: number; location?: string };
                      setArtifactDetails((prev) => ({
                        ...prev,
                        [artifact.id]: `v${latest.version_number ?? "?"} · ${latest.location ?? artifact.location}`,
                      }));
                    })
                    .catch((cause: unknown) => {
                      setLoadError(cause instanceof Error ? cause.message : "Could not load artifact version.");
                    });
                }}
                className="w-full truncate text-left hover:text-bone"
                title={artifact.location}
              >
                {artifact.name} <span className="text-xs">({artifact.artifact_type})</span>
              </button>
              {artifactDetails[artifact.id] && (
                <span className="block truncate pl-2 text-xs" title={artifactDetails[artifact.id]}>
                  Latest: {artifactDetails[artifact.id]}
                </span>
              )}
            </li>
          ))}
        </ul>
      </section>
    </aside>
  );
}
