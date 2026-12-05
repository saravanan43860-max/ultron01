"use client";

import { FormEvent, useState } from "react";
import { useProjectSession } from "@/lib/project-session";

export function SignIn() {
  const { signIn, error } = useProjectSession();
  const [projectId, setProjectId] = useState("");
  const [accessToken, setAccessToken] = useState("");
  const [busy, setBusy] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    setLocalError(null);
    try {
      await signIn(projectId.trim(), accessToken.trim());
      setAccessToken("");
    } catch (cause) {
      setLocalError(cause instanceof Error ? cause.message : "Sign-in failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="flex min-h-screen items-center justify-center p-6">
      <form onSubmit={submit} className="w-full max-w-md space-y-4 rounded border border-seam bg-plate p-6">
        <h1 className="font-display text-2xl">Sign in to a project</h1>
        <p className="text-sm text-dim">Enter the project ID and its access token. The token is exchanged for a short-lived, HttpOnly session cookie and is not stored in browser storage.</p>
        <label className="block text-sm">
          Project ID
          <input required value={projectId} onChange={(event) => setProjectId(event.target.value)}
            autoComplete="off" className="mt-1 w-full rounded border border-seam bg-hull px-3 py-2" />
        </label>
        <label className="block text-sm">
          Project access token
          <input required type="password" value={accessToken} onChange={(event) => setAccessToken(event.target.value)}
            autoComplete="off" className="mt-1 w-full rounded border border-seam bg-hull px-3 py-2" />
        </label>
        {(localError || error) && <p role="alert" className="text-sm text-ember">{localError ?? error}</p>}
        <button disabled={busy} className="w-full rounded bg-ember px-3 py-2 font-medium text-hull disabled:opacity-60">
          {busy ? "Signing in..." : "Sign in"}
        </button>
      </form>
    </main>
  );
}
