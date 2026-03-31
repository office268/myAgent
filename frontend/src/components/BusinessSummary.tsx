import { useState } from 'react'
import { ChevronDown, ChevronUp, CheckCircle2, Loader2, Circle, AlertCircle } from 'lucide-react'

export interface SummaryEvent {
  node: string
  iteration?: number
  data: Record<string, number | boolean | string>
}

interface Props {
  events: SummaryEvent[]
  status: 'running' | 'done' | 'error' | null
  targetLeads: number
}

const NODE_META: Record<string, { label: string; icon: string; desc: (d: Record<string, number | boolean | string>) => string }> = {
  plan_queries:          { label: 'יצירת שאילתות',    icon: '📋', desc: d => `${d.queries ?? 0} שאילתות חיפוש` },
  batch_search:          { label: 'חיפוש באינטרנט',   icon: '🔍', desc: d => `${d.results ?? 0} תוצאות מ-${d.queries ?? 0} שאילתות` },
  chunk_filter:          { label: 'סינון תוכן',        icon: '✂️', desc: d => `${d.kept ?? 0} מתוך ${d.total ?? 0} עברו סינון` },
  deep_scrape:           { label: 'סריקה עמוקה',       icon: '🕷️', desc: d => `${d.scraped ?? 0} עמודי פורום נסרקו` },
  extract_leads:         { label: 'חילוץ לידים',       icon: '🎯', desc: d => `${d.extracted ?? 0} לידים פוטנציאליים` },
  score_and_deduplicate: { label: 'ניקוד ודה-דופ',     icon: '⭐', desc: d => `${d.qualified ?? 0} לידים עברו ניקוד` },
  persist_leads:         { label: 'שמירה',             icon: '💾', desc: d => `${d.new ?? 0} חדשים (${d.total ?? 0} סה"כ)` },
  reflect:               { label: 'הרהור וניתוח',      icon: '🤔', desc: d => d.continue ? `ממשיך לאיטרציה הבאה` : `הסתיים — ${d.persisted ?? 0} לידים` },
}

const NODE_ORDER = ['plan_queries','batch_search','chunk_filter','deep_scrape','extract_leads','score_and_deduplicate','persist_leads','reflect']

export default function BusinessSummary({ events, status, targetLeads }: Props) {
  const [open, setOpen] = useState(true)

  if (!events.length && !status) return null

  // Build per-node state from latest event for each node
  const nodeData: Record<string, SummaryEvent> = {}
  let currentIteration = 1
  let totalPersisted = 0

  for (const e of events) {
    nodeData[e.node] = e
    if (e.iteration) currentIteration = e.iteration
    if (e.node === 'persist_leads' && typeof e.data.total === 'number') {
      totalPersisted = e.data.total
    }
    if (e.node === 'reflect' && typeof e.data.persisted === 'number') {
      totalPersisted = e.data.persisted
    }
  }

  const maxIterations = events.find(e => e.node === 'reflect')?.data.max_iterations as number ?? 3

  // Determine which node is currently running
  const lastCompletedNode = events.length > 0 ? events[events.length - 1].node : null
  const lastIdx = lastCompletedNode ? NODE_ORDER.indexOf(lastCompletedNode) : -1
  const currentNode = status === 'running' && lastIdx < NODE_ORDER.length - 1
    ? NODE_ORDER[lastIdx + 1]
    : null

  const progress = targetLeads > 0 ? Math.min(100, Math.round((totalPersisted / targetLeads) * 100)) : 0

  return (
    <div className="bg-card rounded-xl border border-border overflow-hidden">
      {/* Header */}
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center justify-between px-5 py-4 hover:bg-secondary/30 transition-colors"
      >
        <div className="flex items-center gap-3">
          <span className="text-base font-semibold text-foreground">📊 סיכום עסקי</span>
          <span className="text-xs text-muted-foreground bg-secondary px-2 py-0.5 rounded-full">
            איטרציה {currentIteration}/{maxIterations}
          </span>
          {totalPersisted > 0 && (
            <span className="text-xs font-medium text-primary bg-primary/10 px-2 py-0.5 rounded-full border border-primary/20">
              {totalPersisted}/{targetLeads} לידים
            </span>
          )}
        </div>
        {open ? <ChevronUp size={16} className="text-muted-foreground" /> : <ChevronDown size={16} className="text-muted-foreground" />}
      </button>

      {open && (
        <div className="border-t border-border">
          {/* Progress bar */}
          {targetLeads > 0 && (
            <div className="px-5 py-3 border-b border-border">
              <div className="flex justify-between text-xs text-muted-foreground mb-1.5">
                <span>התקדמות</span>
                <span>{totalPersisted} / {targetLeads} לידים ({progress}%)</span>
              </div>
              <div className="h-2 bg-secondary rounded-full overflow-hidden">
                <div
                  className="h-full bg-primary rounded-full transition-all duration-500"
                  style={{ width: `${progress}%` }}
                />
              </div>
            </div>
          )}

          {/* Node timeline */}
          <div className="p-5 flex flex-col gap-1">
            {NODE_ORDER.map((nodeKey) => {
              const meta = NODE_META[nodeKey]
              const event = nodeData[nodeKey]
              const isRunning = currentNode === nodeKey
              const isDone = !!event
              const isPending = !isDone && !isRunning

              return (
                <div key={nodeKey} className={`flex items-start gap-3 px-3 py-2.5 rounded-lg transition-colors ${
                  isRunning ? 'bg-primary/5 border border-primary/20' :
                  isDone ? 'bg-secondary/30' : ''
                }`}>
                  {/* Status icon */}
                  <div className="mt-0.5 shrink-0">
                    {isDone ? (
                      <CheckCircle2 size={16} className="text-success" />
                    ) : isRunning ? (
                      <Loader2 size={16} className="text-primary animate-spin" />
                    ) : (
                      <Circle size={16} className="text-muted-foreground/30" />
                    )}
                  </div>

                  {/* Node name */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-sm">{meta.icon}</span>
                      <span className={`text-sm font-medium ${isDone ? 'text-foreground' : isRunning ? 'text-primary' : 'text-muted-foreground'}`}>
                        {meta.label}
                      </span>
                    </div>
                    {isDone && event.data && (
                      <p className="text-xs text-muted-foreground mt-0.5 mr-5">{meta.desc(event.data)}</p>
                    )}
                    {isRunning && (
                      <p className="text-xs text-primary/70 mt-0.5 mr-5">מעבד...</p>
                    )}
                  </div>
                </div>
              )
            })}
          </div>

          {/* Reflect notes */}
          {nodeData.reflect?.data.notes && (
            <div className="px-5 pb-4">
              <div className="bg-secondary/50 rounded-lg p-3 border border-border">
                <p className="text-xs font-medium text-muted-foreground mb-1">💡 תובנות הסוכן</p>
                <p className="text-xs text-foreground leading-relaxed">{String(nodeData.reflect.data.notes)}</p>
              </div>
            </div>
          )}

          {/* Error */}
          {status === 'error' && (
            <div className="px-5 pb-4">
              <div className="flex items-center gap-2 text-destructive bg-destructive/10 rounded-lg p-3 border border-destructive/20">
                <AlertCircle size={14} />
                <p className="text-xs">הסוכן נעצר עקב שגיאה — ראה לוג גולמי לפרטים</p>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
