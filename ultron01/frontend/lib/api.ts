export interface Project { id: string; name: string; project_type: string; created_at: string }
export interface ApiError { success: false; error_code: string; message: string; retryable: boolean }

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, { ...init, headers: { "Content-Type": "application/json" } });
  if (!res.ok) {
    const err = (await res.json().catch(() => null)) as ApiError | null;
    throw new Error(err?.message ?? `Request failed (${res.status})`);
  }
  return res.status === 204 ? (undefined as T) : ((await res.json()) as T);
}

export const api = {
  listProjects: () => request<Project[]>("/projects"),
  createProject: (name: string, project_type = "general") =>
    request<Project>("/projects", { method: "POST", body: JSON.stringify({ name, project_type }) }),
  health: () => request<{ status: string; llm_configured: boolean }>("/health"),
};
