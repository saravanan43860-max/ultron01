export interface Project { id: string; name: string; project_type: string; created_at: string }
export interface ProjectSession { project: Project; expires_at: string }
export interface ApiError { success: false; error_code: string; message: string; retryable: boolean }

export class ApiRequestError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly errorCode: string,
  ) {
    super(message);
    this.name = "ApiRequestError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, {
    ...init,
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!res.ok) {
    const err = (await res.json().catch(() => null)) as ApiError | null;
    if (res.status === 401 && !path.startsWith("/auth/session")) {
      window.dispatchEvent(new Event("ultron:session-expired"));
    }
    throw new ApiRequestError(
      err?.message ?? `Request failed (${res.status})`,
      res.status,
      err?.error_code ?? "HTTP_ERROR",
    );
  }
  return res.status === 204 ? (undefined as T) : ((await res.json()) as T);
}

const id = (value: string) => encodeURIComponent(value);

export const api = {
  currentSession: () => request<ProjectSession>("/auth/session"),
  createSession: (projectId: string, accessToken: string) =>
    request<ProjectSession>("/auth/session", {
      method: "POST",
      body: JSON.stringify({ project_id: projectId, access_token: accessToken }),
    }),
  deleteSession: () => request<void>("/auth/session", { method: "DELETE" }),
  project: (projectId: string) => request<Project>(`/projects/${id(projectId)}`),
  health: () => request<{ status: string; llm_configured: boolean }>("/health"),
  listConversations: (projectId: string) =>
    request<Array<{ id: string; project_id: string; title: string; created_at: string }>>(
      `/projects/${id(projectId)}/conversations`,
    ),
  listMessages: (conversationId: string) =>
    request<Array<{ id: string; role: string; content: string; created_at: string }>>(
      `/conversations/${id(conversationId)}/messages`,
    ),
  listArtifacts: (projectId: string) =>
    request<Array<{ id: string; project_id: string; name: string; artifact_type: string; location: string }>>(
      `/projects/${id(projectId)}/artifacts`,
    ),
  createArtifact: (projectId: string, body: {
    name: string;
    artifact_type: string;
    location: string;
    metadata?: Record<string, unknown>;
  }) =>
    request<unknown>(`/projects/${id(projectId)}/artifacts`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  artifact: (projectId: string, artifactId: string) =>
    request<unknown>(`/projects/${id(projectId)}/artifacts/${id(artifactId)}`),
  createArtifactVersion: (projectId: string, artifactId: string, body: { location?: string; metadata?: Record<string, unknown> }) =>
    request<unknown>(`/projects/${id(projectId)}/artifacts/${id(artifactId)}/versions`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  artifactVersions: (projectId: string, artifactId: string) =>
    request<unknown[]>(`/projects/${id(projectId)}/artifacts/${id(artifactId)}/versions`),
  latestArtifactVersion: (projectId: string, artifactId: string) =>
    request<unknown>(`/projects/${id(projectId)}/artifacts/${id(artifactId)}/versions/latest`),
};
