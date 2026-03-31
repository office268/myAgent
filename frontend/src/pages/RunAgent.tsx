import { useState, useEffect, useRef } from 'react'
import { api } from '../lib/api'
import LogStream from '../components/LogStream'
import BusinessSummary, { type SummaryEvent } from '../components/BusinessSummary'
import type { RunStatus } from '../lib/types'
import { Play, Square, MapPin, Target, RotateCcw, CheckCircle2, XCircle, Loader2, Brain, Key, RefreshCw } from 'lucide-react'

const LLM_OPTIONS: Record<string, { label: string; models: string[] }> = {
  anthropic: {
    label: 'Anthropic Claude',
    models: ['claude-sonnet-4-6', 'claude-opus-4-6', 'claude-haiku-4-5-20251001'],
  },
  openai: {
    label: 'OpenAI GPT',
    models: ['gpt-4o', 'gpt-4o-mini'],
  },
  google: {
    label: 'Google Gemini',
    models: ['gemini-1.5-flash', 'gemini-1.5-pro', 'gemini-2.0-flash'],
  },
}

export default function RunAgent() {
  const [targetLeads, setTargetLeads] = useState(20)
  const [location, setLocation] = useState('תל אביב')
  const [maxIter, setMaxIter] = useState(3)
  const [llmProvider, setLlmProvider] = useState('anthropic')
  const [llmModel, setLlmModel] = useState('claude-sonnet-4-6')
  const [llmApiKey, setLlmApiKey] = useState('')
  const [runId, setRunId] = useState<string | null>(null)
  const [status, setStatus] = useState<RunStatus | null>(null)
  const [logs, setLogs] = useState<string[]>([])
  const [summaryEvents, setSummaryEvents] = useState<SummaryEvent[]>([])
  const [starting, setStarting] = useState(false)
  const [modelRefreshState, setModelRefreshState] = useState<'idle' | 'loading' | 'done' | 'error'>('idle')
  const esRef = useRef<EventSource | null>(null)

  async function refreshModel() {
    setModelRefreshState('loading')
    try {
      await api.refreshModel()
      setModelRefreshState('done')
      setTimeout(() => setModelRefreshState('idle'), 3000)
    } catch {
      setModelRefreshState('error')
      setTimeout(() => setModelRefreshState('idle'), 4000)
    }
  }

  const isRunning = status?.status === 'running'

  async function startRun() {
    setStarting(true)
    setLogs([])
    setSummaryEvents([])
    setStatus(null)
    try {
      const { run_id } = await api.startRun({
        target_leads: targetLeads,
        location,
        max_iterations: maxIter,
        llm_provider: llmProvider,
        llm_model: llmModel,
        llm_api_key: llmApiKey,
      })
      setRunId(run_id)
    } finally {
      setStarting(false)
    }
  }

  // Poll run status + open SSE stream when runId is set
  useEffect(() => {
    if (!runId) return

    // SSE log stream
    const es = new EventSource(`/api/runs/${runId}/stream`)
    esRef.current = es
    es.onmessage = (e) => {
      const data = JSON.parse(e.data) as { log?: string; summary?: SummaryEvent; done?: boolean }
      if (data.log) setLogs(prev => [...prev, data.log!])
      if (data.summary) setSummaryEvents(prev => [...prev, data.summary!])
      if (data.done) {
        es.close()
        api.getRun(runId).then(setStatus)
      }
    }
    es.onerror = () => es.close()

    // Poll status every 3s as fallback
    const interval = setInterval(async () => {
      const s = await api.getRun(runId)
      setStatus(s)
      if (s.done) clearInterval(interval)
    }, 3000)

    return () => {
      es.close()
      clearInterval(interval)
    }
  }, [runId])

  return (
    <div className="flex flex-col gap-8 max-w-xl mx-auto">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-foreground">הרצת סוכן</h1>
        <p className="text-muted-foreground text-sm mt-1">הגדר את הפרמטרים והפעל את הסוכן לאיסוף לידים</p>
      </div>

      {/* Config Card */}
      <div className="bg-card rounded-xl border border-border overflow-hidden">
        <div className="p-6 border-b border-border">
          <h2 className="text-base font-semibold text-foreground">הגדרות הרצה</h2>
        </div>
        
        <div className="p-6 flex flex-col gap-5">
          <div className="flex flex-col gap-2">
            <label className="flex items-center gap-2 text-sm font-medium text-foreground">
              <MapPin size={16} className="text-primary" />
              מיקום
            </label>
            <input
              type="text"
              value={location}
              onChange={e => setLocation(e.target.value)}
              disabled={isRunning}
              className="bg-input border border-border rounded-lg px-4 py-3 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary disabled:opacity-50 disabled:cursor-not-allowed transition-all"
            />
          </div>

          <div className="flex flex-col gap-2">
            <label className="flex items-center gap-2 text-sm font-medium text-foreground">
              <Target size={16} className="text-primary" />
              יעד לידים
            </label>
            <input
              type="number"
              min={1} max={200}
              value={targetLeads}
              onChange={e => setTargetLeads(Number(e.target.value))}
              disabled={isRunning}
              className="bg-input border border-border rounded-lg px-4 py-3 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary disabled:opacity-50 disabled:cursor-not-allowed transition-all"
            />
          </div>

          <div className="flex flex-col gap-2">
            <label className="flex items-center gap-2 text-sm font-medium text-foreground">
              <RotateCcw size={16} className="text-primary" />
              מקסימום איטרציות
            </label>
            <input
              type="number"
              min={1} max={10}
              value={maxIter}
              onChange={e => setMaxIter(Number(e.target.value))}
              disabled={isRunning}
              className="bg-input border border-border rounded-lg px-4 py-3 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary disabled:opacity-50 disabled:cursor-not-allowed transition-all"
            />
          </div>

          {/* LLM Selection */}
          <div className="border-t border-border pt-4 flex flex-col gap-4">
            <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wide">מודל בינה מלאכותית</p>

            <div className="flex gap-3">
              <div className="flex flex-col gap-2 flex-1">
                <label className="flex items-center gap-2 text-sm font-medium text-foreground">
                  <Brain size={16} className="text-primary" />
                  ספק
                </label>
                <select
                  value={llmProvider}
                  onChange={e => {
                    const p = e.target.value
                    setLlmProvider(p)
                    setLlmModel(LLM_OPTIONS[p].models[0])
                  }}
                  disabled={isRunning}
                  className="bg-input border border-border rounded-lg px-4 py-3 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary disabled:opacity-50 disabled:cursor-not-allowed transition-all"
                >
                  {Object.entries(LLM_OPTIONS).map(([key, { label }]) => (
                    <option key={key} value={key}>{label}</option>
                  ))}
                </select>
              </div>

              <div className="flex flex-col gap-2 flex-1">
                <label className="text-sm font-medium text-foreground">מודל</label>
                <select
                  value={llmModel}
                  onChange={e => setLlmModel(e.target.value)}
                  disabled={isRunning}
                  className="bg-input border border-border rounded-lg px-4 py-3 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary disabled:opacity-50 disabled:cursor-not-allowed transition-all"
                >
                  {LLM_OPTIONS[llmProvider].models.map(m => (
                    <option key={m} value={m}>{m}</option>
                  ))}
                </select>
              </div>
            </div>

            <div className="flex flex-col gap-2">
              <label className="flex items-center gap-2 text-sm font-medium text-foreground">
                <Key size={16} className="text-primary" />
                API Key
              </label>
              <input
                type="password"
                value={llmApiKey}
                onChange={e => setLlmApiKey(e.target.value)}
                disabled={isRunning}
                placeholder="השאר ריק לשימוש מ-Railway Variables"
                className="bg-input border border-border rounded-lg px-4 py-3 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary disabled:opacity-50 disabled:cursor-not-allowed transition-all"
              />
            </div>
          </div>

          {/* Embedding model refresh */}
          <div className="border-t border-border pt-4 flex items-center justify-between">
            <div className="flex flex-col gap-0.5">
              <span className="text-sm font-medium text-foreground">מודל Embedding</span>
              <span className="text-xs text-muted-foreground">paraphrase-multilingual-MiniLM-L12-v2</span>
            </div>
            <button
              onClick={refreshModel}
              disabled={modelRefreshState === 'loading' || isRunning}
              title="הורד מחדש מ-HuggingFace"
              className="flex items-center gap-1.5 px-3 py-1.5 text-xs rounded-lg border border-border bg-muted hover:bg-accent disabled:opacity-50 disabled:cursor-not-allowed transition-all text-foreground"
            >
              {modelRefreshState === 'loading' ? (
                <><Loader2 size={13} className="animate-spin" /> מוריד...</>
              ) : modelRefreshState === 'done' ? (
                <><CheckCircle2 size={13} className="text-green-500" /> עודכן</>
              ) : modelRefreshState === 'error' ? (
                <><XCircle size={13} className="text-red-500" /> שגיאה</>
              ) : (
                <><RefreshCw size={13} /> רענן מודל</>
              )}
            </button>
          </div>
        </div>

        <div className="p-6 pt-0 flex gap-3">
          <button
            onClick={startRun}
            disabled={isRunning || starting}
            className="flex-1 flex items-center justify-center gap-2 py-3.5 bg-primary hover:bg-primary/90 disabled:bg-muted disabled:text-muted-foreground text-primary-foreground rounded-xl font-semibold shadow-lg shadow-primary/25 disabled:shadow-none transition-all"
          >
            {starting ? (
              <>
                <Loader2 size={18} className="animate-spin" />
                <span>מתחיל...</span>
              </>
            ) : isRunning ? (
              <>
                <Loader2 size={18} className="animate-spin" />
                <span>הסוכן רץ...</span>
              </>
            ) : (
              <>
                <Play size={18} />
                <span>הפעל סוכן</span>
              </>
            )}
          </button>

          {/* Stop button — visible only while running */}
          {isRunning && runId && (
            <button
              onClick={async () => {
                await api.cancelRun(runId)
                const s = await api.getRun(runId)
                setStatus(s)
              }}
              className="flex items-center justify-center gap-2 px-5 py-3.5 bg-destructive/10 hover:bg-destructive/20 text-destructive border border-destructive/30 rounded-xl font-semibold transition-all"
              title="עצור ריצה"
            >
              <Square size={18} />
              <span className="hidden sm:inline">עצור</span>
            </button>
          )}
        </div>
      </div>

      {/* Status badge */}
      {status && (
        <div className={`flex items-center justify-center gap-2 text-sm font-medium py-4 rounded-xl border ${
          status.status === 'done' 
            ? 'bg-success/10 text-success border-success/20' 
            : status.status === 'error' 
            ? 'bg-destructive/10 text-destructive border-destructive/20' 
            : 'bg-warning/10 text-warning border-warning/20'
        }`}>
          {status.status === 'done' && (
            <>
              <CheckCircle2 size={18} />
              <span>הסתיים בהצלחה - {status.persisted_count} לידים נשמרו</span>
            </>
          )}
          {status.status === 'error' && (
            <>
              <XCircle size={18} />
              <span>שגיאה: {status.error}</span>
            </>
          )}
          {status.status === 'running' && (
            <>
              <Loader2 size={18} className="animate-spin" />
              <span>הסוכן רץ...</span>
            </>
          )}
        </div>
      )}

      {/* Business Summary */}
      <BusinessSummary
        events={summaryEvents}
        status={status?.status ?? (isRunning ? 'running' : null)}
        targetLeads={targetLeads}
      />

      {/* Raw Log Stream */}
      <LogStream logs={logs} status={status?.status ?? (isRunning ? 'running' : null)} />
    </div>
  )
}
