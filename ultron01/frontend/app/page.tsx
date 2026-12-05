"use client";
import { useCallback, useEffect, useState } from "react";
import { api, type Project } from "@/lib/api";
import { Sidebar } from "@/components/Sidebar";
import { Workspace } from "@/components/Workspace";
import { OutputPanel } from "@/components/OutputPanel";

export default function Home() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [llmReady, setLlmReady] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [list, h] = await Promise.all([api.listProjects(), api.health()]);
      setProjects(list);
      setLlmReady(h.llm_configured);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Cannot reach the backend.");
    }
  }, []);

  useEffect(() => { void load(); }, [load]);

  const create = async (name: string) => {
    try {
      const p = await api.createProject(name);
      setProjects((prev) => [p, ...prev]);
      setActiveId(p.id);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not create project.");
    }
  };

  return (
    <div className="flex h-screen">
      <Sidebar projects={projects} activeId={activeId} error={error} onSelect={setActiveId} onCreate={create} />
      <Workspace key={activeId ?? "none"} project={projects.find((p) => p.id === activeId) ?? null} llmReady={llmReady} />
      <OutputPanel />
    </div>
  );
}
