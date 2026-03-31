import { useState, useEffect, useRef } from 'react'
import { api } from '../lib/api'
import LogStream from '../components/LogStream'
import type { RunStatus } from '../lib/types'

export default function RunAgent() {
  const [targetLeads, setTargetLeads] = useState(20)
  const [location, setLocation] = useState('תל אביב')
  const [maxIter, setMaxIter] = useState(3)
  const [runId, setRunId] = useState<string | null>(null)
  const [status, setStatus] = useState<RunStatus | null>(null)
  const [logs, setLogs] = useState<string[]>([])
  const [starting, setStarting] = useState(false)
  const esRef = useRef<EventSource | null>(null)

  const isRunning = status?.status === 'running'

  async function startRun() {
    setStarting(true)
    setLogs([])
    setStatus(null)
    try {
      const { run_id } = await api.startRun({ target_leads: targetLeads, location, max_iterations: maxIter })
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
      const data = JSON.parse(e.data) as { log?: string; status?: RunStatus['status']; done?: boolean }
      if (data.log) setLogs(prev => [...prev, data.log!])
      if (data.done) {
        es.close()
        // final status fetch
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
    <div className="flex flex-col gap-6 max-w-lg mx-auto">
      <h1 className="text-xl font-bold text-gray-800">הרצת סוכן</h1>

      <div className="bg-white rounded-xl border border-gray-200 p-6 flex flex-col gap-4">
        <div className="flex flex-col gap-1">
          <label className="text-sm font-medium text-gray-700">מיקום</label>
          <input
            type="text"
            value={location}
            onChange={e => setLocation(e.target.value)}
            disabled={isRunning}
            className="border border-gray-200 rounded-lg px-3 py-2 text-sm disabled:bg-gray-50"
          />
        </div>

        <div className="flex flex-col gap-1">
          <label className="text-sm font-medium text-gray-700">יעד לידים</label>
          <input
            type="number"
            min={1} max={200}
            value={targetLeads}
            onChange={e => setTargetLeads(Number(e.target.value))}
            disabled={isRunning}
            className="border border-gray-200 rounded-lg px-3 py-2 text-sm disabled:bg-gray-50"
          />
        </div>

        <div className="flex flex-col gap-1">
          <label className="text-sm font-medium text-gray-700">מקסימום איטרציות</label>
          <input
            type="number"
            min={1} max={10}
            value={maxIter}
            onChange={e => setMaxIter(Number(e.target.value))}
            disabled={isRunning}
            className="border border-gray-200 rounded-lg px-3 py-2 text-sm disabled:bg-gray-50"
          />
        </div>

        <button
          onClick={startRun}
          disabled={isRunning || starting}
          className="w-full py-2.5 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-300 text-white rounded-xl font-medium transition-colors"
        >
          {starting ? 'מתחיל...' : isRunning ? 'רץ...' : '▶ הפעל סוכן'}
        </button>
      </div>

      {/* Status badge */}
      {status && (
        <div className={`text-center text-sm font-medium py-2 rounded-lg ${
          status.status === 'done' ? 'bg-green-50 text-green-700' :
          status.status === 'error' ? 'bg-red-50 text-red-700' :
          'bg-yellow-50 text-yellow-700'
        }`}>
          {status.status === 'done' && `✓ הסתיים — ${status.persisted_count} לידים נשמרו`}
          {status.status === 'error' && `✗ שגיאה: ${status.error}`}
          {status.status === 'running' && '⟳ הסוכן רץ...'}
        </div>
      )}

      <LogStream logs={logs} status={status?.status ?? (isRunning ? 'running' : null)} />
    </div>
  )
}
