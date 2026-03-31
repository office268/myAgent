import type { Lead, Stats, RunStatus } from './types'

const BASE = '/api'

async function get<T>(path: string, params?: Record<string, string | number | boolean>): Promise<T> {
  const url = new URL(BASE + path, window.location.origin)
  if (params) {
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') url.searchParams.set(k, String(v))
    })
  }
  const res = await fetch(url.toString())
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export const api = {
  getLeads: (params: {
    min_score?: number
    platform?: string
    city?: string
    has_phone?: boolean
  }) => get<Lead[]>('/leads', params as Record<string, string | number | boolean>),

  getStats: () => get<Stats>('/leads/stats'),

  deleteLeads: () =>
    fetch(BASE + '/leads', { method: 'DELETE' }).then(r => r.json()),

  startRun: (body: {
    target_leads: number;
    location: string;
    max_iterations: number;
    llm_provider: string;
    llm_model: string;
    llm_api_key: string;
  }) =>
    fetch(BASE + '/runs', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }).then(r => r.json()) as Promise<{ run_id: string }>,

  getRun: (runId: string) => get<RunStatus>(`/runs/${runId}`),

  cancelRun: (runId: string) =>
    fetch(BASE + `/runs/${runId}/cancel`, { method: 'POST' }).then(r => r.json()),

  refreshModel: () =>
    fetch(BASE + '/admin/model/refresh', { method: 'POST' }).then(r => r.json()) as Promise<{ status: string; detail?: string }>,

  exportUrl: (format: 'csv' | 'json', params: { min_score?: number; platform?: string; city?: string }) => {
    const url = new URL(BASE + `/export/${format}`, window.location.origin)
    Object.entries(params).forEach(([k, v]) => {
      if (v) url.searchParams.set(k, String(v))
    })
    return url.toString()
  },
}
