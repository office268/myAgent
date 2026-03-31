import { useEffect, useRef } from 'react'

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

  const statusColor =
    status === 'done' ? 'text-green-400' :
    status === 'error' ? 'text-red-400' :
    'text-yellow-300'

  const statusLabel =
    status === 'done' ? '✓ הסוכן סיים' :
    status === 'error' ? '✗ שגיאה' :
    '⟳ רץ...'

  return (
    <div className="bg-gray-900 rounded-xl overflow-hidden">
      <div className="flex items-center justify-between px-4 py-2 bg-gray-800">
        <span className="text-xs text-gray-400 font-mono">לוג חי</span>
        {status && <span className={`text-xs font-medium ${statusColor}`}>{statusLabel}</span>}
      </div>
      <div className="p-4 h-64 overflow-y-auto font-mono text-xs leading-relaxed">
        {logs.map((line, i) => (
          <div key={i} className="text-gray-300 whitespace-pre-wrap">{line}</div>
        ))}
        {status === 'running' && (
          <div className="flex gap-1 mt-1">
            <span className="animate-pulse text-yellow-300">▋</span>
          </div>
        )}
        <div ref={bottomRef} />
      </div>
    </div>
  )
}
