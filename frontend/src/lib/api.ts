export interface JobStatus {
  job_id: string;
  status: string;
  progress: number;
  error: string | null;
}

export interface Building {
  id: number;
  height_m: number | null;
  confidence: number | null;
  is_metric: boolean;
  bbox: number[];
  area_px: number;
}

export interface ResultsOut {
  job_id: string;
  is_metric: boolean;
  notes: string;
  dem_source: string;
  buildings: Building[];
  image_urls: Record<string, string>;
  export_urls: Record<string, string>;
}

export async function uploadImage(file: File, dem?: File | null): Promise<{ job_id: string }> {
  const fd = new FormData();
  fd.append("file", file);
  if (dem) fd.append("dem", dem);
  const res = await fetch("/api/upload", { method: "POST", body: fd });
  if (!res.ok) throw new Error(`Upload failed: ${res.status}`);
  return res.json();
}

export async function getStatus(jobId: string): Promise<JobStatus> {
  const res = await fetch(`/api/status/${jobId}`);
  if (!res.ok) throw new Error(`Status failed: ${res.status}`);
  return res.json();
}

export async function getResults(jobId: string): Promise<ResultsOut> {
  const res = await fetch(`/api/results/${jobId}`);
  if (!res.ok) throw new Error(`Results failed: ${res.status}`);
  return res.json();
}
