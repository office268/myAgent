import { useEffect, useRef } from 'react'
import { Terminal, CheckCircle2, XCircle, Loader2 } from 'lucide-react'

interface Props {
  logs: string[]
  status: 'running' | 'done' | 'error' | null
}

export default function LogStream({ logs, status }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [logs])

  if (!logs.length && !status) return null

  return (
    <div className="bg-card rounded-xl border border-border overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-5 py-3 border-b border-border bg-secondary/30">
        <div className="flex items-center gap-2">
          <Terminal size={16} className="text-muted-foreground" />
          <span className="text-sm font-medium text-foreground">לוג חי</span>
        </div>
        {status && (
          <div className={`flex items-center gap-1.5 text-xs font-medium ${
            status === 'done' ? 'text-success' :
            status === 'error' ? 'text-destructive' :
            'text-warning'
          }`}>
            {status === 'done' && <CheckCircle2 size={14} />}
            {status === 'error' && <XCircle size={14} />}
            {status === 'running' && <Loader2 size={14} className="animate-spin" />}
            <span>
              {status === 'done' ? 'הסוכן סיים' :
               status === 'error' ? 'שגיאה' :
               'רץ...'}
            </span>
          </div>
        )}
      </div>
      
      {/* Logs */}
      <div className="p-5 h-72 overflow-y-auto font-mono text-xs leading-relaxed bg-background/50">
        {logs.map((line, i) => (
          <div key={i} className="text-muted-foreground whitespace-pre-wrap py-0.5 hover:text-foreground transition-colors">
            <span className="text-primary/50 select-none">{String(i + 1).padStart(3, ' ')} | </span>
            {line}
          </div>
        ))}
        {status === 'running' && (
          <div className="flex items-center gap-1 mt-2">
            <span className="w-2 h-4 bg-primary animate-pulse rounded-sm" />
          </div>
        )}
        <div ref={bottomRef} />
      </div>
    </div>
  )
}
