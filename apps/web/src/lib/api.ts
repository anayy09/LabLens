const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface FetchOptions extends RequestInit {
  token?: string;
}

class ApiError extends Error {
  status: number;
  
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function fetchApi<T>(
  endpoint: string,
  options: FetchOptions = {}
): Promise<T> {
  const { token, ...fetchOptions } = options;
  
  const headers: HeadersInit = {
    "Content-Type": "application/json",
    ...options.headers,
  };
  
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  
  const response = await fetch(`${API_URL}${endpoint}`, {
    ...fetchOptions,
    headers,
  });
  
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Request failed" }));
    throw new ApiError(error.detail || "Request failed", response.status);
  }
  
  return response.json();
}

// Auth API
export const authApi = {
  login: (email: string, password: string) =>
    fetchApi<{ access_token: string; user: User }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  
  register: (email: string, password: string, fullName?: string) =>
    fetchApi<{ access_token: string; user: User }>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password, full_name: fullName }),
    }),
  
  getMe: (token: string) =>
    fetchApi<User>("/auth/me", { token }),
  
  updateMe: (token: string, data: Partial<User>) =>
    fetchApi<User>("/auth/me", {
      method: "PATCH",
      token,
      body: JSON.stringify(data),
    }),
};

// Reports API
export const reportsApi = {
  upload: async (token: string, file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    
    const response = await fetch(`${API_URL}/reports/upload`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
      },
      body: formData,
    });
    
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: "Upload failed" }));
      throw new ApiError(error.detail || "Upload failed", response.status);
    }
    
    return response.json() as Promise<Report>;
  },
  
  list: async (token: string, status?: string): Promise<Report[]> => {
    const data = await fetchApi<{ reports: Report[]; total: number }>(
      `/reports${status ? `?status=${status}` : ""}`,
      { token }
    );
    return Array.isArray(data) ? data : (data.reports || []);
  },
  
  get: (token: string, id: string) =>
    fetchApi<Report>(`/reports/${id}`, { token }),
  
  getResults: async (token: string, id: string): Promise<LabResult[]> => {
    const data = await fetchApi<{ results: LabResult[]; total: number }>(`/reports/${id}/results`, { token });
    return Array.isArray(data) ? data : (data.results || []);
  },
  
  approve: (token: string, id: string) =>
    fetchApi<{ message: string }>(`/reports/${id}/approve`, {
      method: "POST",
      token,
    }),
  
  delete: (token: string, id: string) =>
    fetchApi<{ message: string }>(`/reports/${id}`, {
      method: "DELETE",
      token,
    }),
};

// Results API
export const resultsApi = {
  list: (token: string, params?: {
    marker_id?: string;
    from?: string;
    to?: string;
    approved_only?: boolean;
  }) => {
    const query = new URLSearchParams();
    if (params?.marker_id) query.set("marker_id", params.marker_id);
    if (params?.from) query.set("from", params.from);
    if (params?.to) query.set("to", params.to);
    if (params?.approved_only !== undefined) query.set("approved_only", String(params.approved_only));
    
    return fetchApi<LabResult[]>(
      `/results?${query}`,
      { token }
    );
  },
  
  get: (token: string, id: string) =>
    fetchApi<LabResult>(`/results/${id}`, { token }),
  
  update: (token: string, id: string, data: Partial<LabResult>) =>
    fetchApi<LabResult>(`/results/${id}`, {
      method: "PATCH",
      token,
      body: JSON.stringify(data),
    }),
  
  delete: (token: string, id: string) =>
    fetchApi<{ message: string }>(`/results/${id}`, {
      method: "DELETE",
      token,
    }),
};

// Markers API
export const markersApi = {
  search: (query: string) =>
    fetchApi<MarkerInfo[]>(`/markers/search?q=${encodeURIComponent(query)}`),
  
  get: (markerId: string) =>
    fetchApi<MarkerInfo>(`/markers/${markerId}`),
  
  list: async (token: string, category?: string): Promise<MarkerInfo[]> => {
    const data = await fetchApi<{ markers: MarkerInfo[] }>(
      `/markers${category ? `?category=${encodeURIComponent(category)}` : ""}`,
      { token }
    );
    return Array.isArray(data) ? data : (data.markers || []);
  },
  
  getCategories: () =>
    fetchApi<string[]>("/markers/categories"),
  
  getTimeline: async (token: string, markerId: string, from?: string, to?: string): Promise<LabResult[]> => {
    const query = new URLSearchParams();
    if (from) query.set("from", from);
    if (to) query.set("to", to);
    
    return fetchApi<LabResult[]>(
      `/markers/${markerId}/timeline?${query}`,
      { token }
    );
  },
};

// AI API
export const aiApi = {
  explainMarker: (token: string, data: {
    marker_id: string;
    recent_values: number[];
    ref_low?: number;
    ref_high?: number;
    units?: string;
  }) =>
    fetchApi<AIExplanation>("/ai/explain-marker", {
      method: "POST",
      token,
      body: JSON.stringify(data),
    }),
  
  generateQuestions: (token: string, data: {
    selected_markers: string[];
    trends_summary: string;
  }) =>
    fetchApi<{
      questions: string[];
      disclaimer: string;
    }>("/ai/generate-questions", {
      method: "POST",
      token,
      body: JSON.stringify(data),
    }),
  
  generateBrief: (token: string, data: {
    marker_ids: string[];
    date_from?: string;
    date_to?: string;
  }) =>
    fetchApi<VisitBrief>("/ai/visit-brief", {
      method: "POST",
      token,
      body: JSON.stringify(data),
    }),
};

// Dashboard API
export const dashboardApi = {
  getSummary: (token: string) =>
    fetchApi<DashboardSummary>("/dashboard/summary", { token }),
  
  compare: (token: string, reportId1: string, reportId2: string) =>
    fetchApi<CompareResponse>("/dashboard/compare", {
      method: "POST",
      token,
      body: JSON.stringify({
        report_id_1: reportId1,
        report_id_2: reportId2,
      }),
    }),
  
  getMarkersSummary: (token: string) =>
    fetchApi<{ markers: MarkerSummary[] }>("/dashboard/markers-summary", { token }),
};

// Types
export interface User {
  id: string;
  email: string;
  full_name?: string;
  unit_preference: string;
  theme_preference: string;
  created_at: string;
}

export interface Report {
  id: string;
  filename: string;
  original_filename: string;
  file_size?: number;
  mime_type?: string;
  source_type: string;
  status: string;
  extraction_error?: string;
  collected_date?: string;
  uploaded_at: string;
  processed_at?: string;
  result_count?: number;
}

export interface LabResult {
  id: string;
  report_id: string;
  marker_id: string;
  marker_display: string;
  value: number;
  value_text?: string;
  units?: string;
  ref_low?: number;
  ref_high?: number;
  collected_date: string;
  notes?: string;
  is_approved: boolean;
  is_out_of_range?: boolean;
  delta_from_previous?: number;
}

export interface MarkerInfo {
  marker_id: string;
  display_name: string;
  category?: string;
  synonyms: string[];
  typical_units?: string;
  us_units?: string;
  si_units?: string;
  description_stub?: string;
  ref_low_typical?: number;
  ref_high_typical?: number;
}

export interface MarkerTimeline {
  marker_id: string;
  marker_display: string;
  points: Array<{
    date: string;
    value: number;
    units?: string;
    ref_low?: number;
    ref_high?: number;
    report_id: string;
    is_out_of_range: boolean;
  }>;
  latest_value: number;
  latest_date: string;
  min_value: number;
  max_value: number;
  trend: "up" | "down" | "stable";
}

export interface MarkerSummary {
  marker_id: string;
  marker_display: string;
  latest_value: number;
  latest_date: string;
  units?: string;
  ref_low?: number;
  ref_high?: number;
  is_out_of_range: boolean;
  data_points: number;
}

export interface DashboardSummary {
  latest_upload?: Report;
  out_of_range_count: number;
  total_markers_tracked: number;
  biggest_deltas: Array<{
    marker_id: string;
    marker_display: string;
    latest_value: number;
    previous_value: number;
    delta_percent: number;
    units?: string;
    latest_date: string;
    previous_date: string;
  }>;
}

export interface CompareResponse {
  report_1: Report;
  report_2: Report;
  differences: Array<{
    marker_id: string;
    marker_display: string;
    value_1?: number;
    value_2?: number;
    delta_percent?: number;
    units?: string;
    in_both: boolean;
    only_in?: string;
  }>;
  common_markers: string[];
}

export interface AIExplanation {
  explanation: string;
  what_it_means: string;
  when_to_ask_doctor: string;
  disclaimer: string;
}

export interface VisitBrief {
  summary: string[];
  questions: string[];
  disclaimer: string;
  marker_summaries?: Array<{
    marker_id: string;
    marker_display: string;
    latest_value: number;
    units: string;
    ref_range?: string;
    status: "normal" | "high" | "low";
    trend: "increasing" | "decreasing" | "stable";
  }>;
}
