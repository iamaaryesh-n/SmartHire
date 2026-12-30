import { useAuth } from "../store/auth";

const BASE: string = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api";

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export interface Job {
  id: number;
  title: string;
  description: string;
  created_at: string;
}

export interface Resume {
  id: number;
  job_id: number;
  display_name: string;
  page_count: number;
  created_at: string;
}

export interface Evidence {
  skill: string;
  snippet: string;
}

export interface Requirement {
  label: string;
  options: string[];
}

export interface RankedCandidate {
  rank: number;
  resume_id: number;
  display_name: string;
  score: number;
  breakdown: { semantic: number; skills: number; experience: number };
  matched_required: string[];
  missing_required: string[];
  matched_preferred: string[];
  years_experience: number;
  explanation: string;
  evidence: Evidence[];
  summary: string | null;
  candidate_name: string | null;
  email: string | null;
  phone: string | null;
  requirements_met: boolean[];
}

export interface RankingOut {
  ranked: RankedCandidate[];
  failed: { resume_id: number; display_name: string }[];
  requirements: Requirement[];
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = useAuth.getState().token;
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body && !(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  const res = await fetch(BASE + path, { ...init, headers });
  if (res.status === 401 && token) useAuth.getState().logout();
  if (!res.ok) {
    let msg = res.statusText || "Request failed";
    try {
      const d = (await res.json()) as { detail?: unknown };
      msg = typeof d.detail === "string" ? d.detail : "Invalid input";
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(res.status, msg);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

const json = (body: unknown): RequestInit => ({ method: "POST", body: JSON.stringify(body) });

export const api = {
  register: (email: string, password: string) =>
    request<{ id: number }>("/auth/register", json({ email, password })),
  login: (email: string, password: string) =>
    request<{ access_token: string }>("/auth/login", json({ email, password })),
  deleteMe: () => request<void>("/auth/me", { method: "DELETE" }),

  listJobs: () => request<Job[]>("/jobs"),
  getJob: (id: number) => request<Job>(`/jobs/${id}`),
  createJob: (title: string, description: string) =>
    request<Job>("/jobs", json({ title, description })),
  deleteJob: (id: number) => request<void>(`/jobs/${id}`, { method: "DELETE" }),

  listResumes: (jobId: number) => request<Resume[]>(`/jobs/${jobId}/resumes`),
  uploadResume: (jobId: number, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<Resume>(`/jobs/${jobId}/resumes`, { method: "POST", body: form });
  },
  deleteResume: (jobId: number, id: number) =>
    request<void>(`/jobs/${jobId}/resumes/${id}`, { method: "DELETE" }),

  rank: (jobId: number, summaries = false) =>
    request<RankingOut>(`/jobs/${jobId}/rank?summaries=${summaries}`, { method: "POST" }),
  exportCsv: async (jobId: number, resumeIds: number[] | null): Promise<Blob> => {
    const token = useAuth.getState().token;
    const res = await fetch(`${BASE}/jobs/${jobId}/export`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
      body: JSON.stringify({ resume_ids: resumeIds }),
    });
    if (res.status === 401 && token) useAuth.getState().logout();
    if (!res.ok) throw new ApiError(res.status, "Export failed. Try again in a minute.");
    return res.blob();
  },
};
