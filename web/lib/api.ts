import type { JobResponse } from "./types";

const BASE =
  process.env.NEXT_PUBLIC_API_URL ??
  "http://localhost:8000";

export async function submitAnalysis(formData: FormData): Promise<string> {
  const res = await fetch(`${BASE}/analyze`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail ?? `HTTP ${res.status}`);
  }
  const { job_id } = await res.json();
  return job_id as string;
}

export async function pollReport(jobId: string): Promise<JobResponse> {
  const res = await fetch(`${BASE}/report/${jobId}`);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const detail =
      typeof body.detail === "string"
        ? body.detail
        : typeof body.message === "string"
          ? body.message
          : `HTTP ${res.status}`;
    throw new Error(detail);
  }
  return res.json() as Promise<JobResponse>;
}
