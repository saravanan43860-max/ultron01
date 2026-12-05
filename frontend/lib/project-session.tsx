"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api, ApiRequestError, type Project, type ProjectSession } from "@/lib/api";

interface ProjectSessionState {
  project: Project | null;
  expiresAt: string | null;
  loading: boolean;
  error: string | null;
  signIn: (projectId: string, accessToken: string) => Promise<void>;
  signOut: () => Promise<void>;
  refresh: () => Promise<void>;
}

const ProjectSessionContext = createContext<ProjectSessionState | null>(null);

export function ProjectSessionProvider({ children }: { children: React.ReactNode }) {
  const [session, setSession] = useState<ProjectSession | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    try {
      const current = await api.currentSession();
      setSession(current);
      setError(null);
    } catch (cause) {
      setSession(null);
      if (cause instanceof ApiRequestError && cause.errorCode === "SESSION_EXPIRED") {
        setError("No active session, or your session expired. Sign in with your project credentials.");
      } else if (!(cause instanceof ApiRequestError && cause.status === 401)) {
        setError(cause instanceof Error ? cause.message : "Could not reach the API.");
      } else {
        setError(null);
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    const expired = () => {
      setSession(null);
      setError("Your project session expired. Sign in again.");
    };
    window.addEventListener("ultron:session-expired", expired);
    return () => window.removeEventListener("ultron:session-expired", expired);
  }, []);

  const signIn = useCallback(async (projectId: string, accessToken: string) => {
    setError(null);
    try {
      const created = await api.createSession(projectId, accessToken);
      setSession(created);
    } catch (cause) {
      setSession(null);
      const failure = cause instanceof Error ? cause.message : "Sign-in failed.";
      setError(failure);
      throw cause;
    }
  }, []);

  const signOut = useCallback(async () => {
    try {
      await api.deleteSession();
      setSession(null);
      setError(null);
    } catch (cause) {
      setError(cause instanceof Error ? `Could not end the session: ${cause.message}` : "Could not end the session.");
    }
  }, []);

  const value = useMemo(
    () => ({ project: session?.project ?? null, expiresAt: session?.expires_at ?? null,
      loading, error, signIn, signOut, refresh }),
    [session, loading, error, signIn, signOut, refresh],
  );
  return <ProjectSessionContext.Provider value={value}>{children}</ProjectSessionContext.Provider>;
}

export function useProjectSession(): ProjectSessionState {
  const value = useContext(ProjectSessionContext);
  if (!value) throw new Error("useProjectSession must be used inside ProjectSessionProvider.");
  return value;
}
