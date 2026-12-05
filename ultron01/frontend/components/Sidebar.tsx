"use client";
import { useState } from "react";
import type { Project } from "@/lib/api";

interface Props {
  projects: Project[];
  activeId: string | null;
  error: string | null;
  onSelect: (id: string) => void;
  onCreate: (name: string) => Promise<void>;
}

export function Sidebar({ projects, activeId, error, onSelect, onCreate }: Props) {
  const [name, setName] = useState("");
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    await onCreate(name.trim());
    setName("");
  };
  return (
    <aside className="flex w-64 shrink-0 flex-col border-r border-seam bg-plate">
      <div className="flex items-center gap-2 px-4 py-4">
        <span className="core h-2.5 w-2.5 rounded-full bg-ember" aria-hidden />
        <span className="font-display text-lg font-bold tracking-wide">ULTRON_01</span>
      </div>
      <form onSubmit={submit} className="px-3 pb-3">
        <label htmlFor="np" className="sr-only">Project name</label>
        <input id="np" value={name} onChange={(e) => setName(e.target.value)} placeholder="Name a new project"
          className="w-full rounded border border-seam bg-hull px-3 py-2 text-sm placeholder:text-dim" />
        <button className="mt-2 w-full rounded bg-ember px-3 py-2 text-sm font-medium text-hull hover:brightness-110">
          Create project
        </button>
      </form>
      {error && <p role="alert" className="px-4 pb-2 text-xs text-ember">{error}</p>}
      <nav aria-label="Projects" className="flex-1 overflow-y-auto px-2">
        {projects.length === 0 && <p className="px-2 py-3 text-sm text-dim">No projects yet. Name one above to begin.</p>}
        {projects.map((p) => (
          <button key={p.id} onClick={() => onSelect(p.id)} aria-current={p.id === activeId}
            className={`block w-full truncate rounded px-3 py-2 text-left text-sm ${p.id === activeId ? "bg-seam text-bone" : "text-dim hover:bg-seam/50"}`}>
            {p.name}
          </button>
        ))}
      </nav>
    </aside>
  );
}
