export interface Lead {
  id: string
  name: string | null
  phone: string | null
  phone_normalized: string | null
  email: string | null
  facebook_url: string | null
  instagram_handle: string | null
  event_location: string | null
  event_date: string | null
  source_url: string
  source_platform: string
  raw_snippet: string
  score: number
  confidence: number
  discovered_at: string
  run_id: string
}

export interface Stats {
  total: number
  with_phone: number
  avg_score: number
  unique_cities: number
  by_platform: Record<string, number>
  top_cities: Record<string, number>
  score_buckets: Record<string, number>
}

export interface RunStatus {
  run_id: string
  status: 'running' | 'done' | 'error'
  logs: string[]
  persisted_count: number
  done: boolean
  error: string | null
}
