import type { Lead } from '../lib/types'

interface Props {
  lead: Lead
  onClose: () => void
}

function Row({ label, value }: { label: string; value?: string | number | null }) {
  if (!value && value !== 0) return null
  return (
    <div className="flex gap-2 text-sm">
      <span className="text-gray-500 w-28 shrink-0">{label}</span>
      <span className="text-gray-900 break-all">{value}</span>
    </div>
  )
}

export default function LeadDetail({ lead, onClose }: Props) {
  return (
    <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center bg-black/30" onClick={onClose}>
      <div
        className="bg-white w-full sm:max-w-lg rounded-t-2xl sm:rounded-2xl shadow-xl p-6 max-h-[85vh] overflow-y-auto"
        onClick={e => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex justify-between items-start mb-4">
          <div>
            <h2 className="text-lg font-bold text-gray-900">{lead.name ?? 'ללא שם'}</h2>
            <p className="text-xs text-gray-400">ID: {lead.id}</p>
          </div>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-xl leading-none">✕</button>
        </div>

        {/* Score */}
        <div className="mb-4 p-3 bg-gray-50 rounded-xl flex gap-6">
          <div className="text-center">
            <p className="text-2xl font-bold text-gray-900">{Math.round(lead.score)}</p>
            <p className="text-xs text-gray-500">ניקוד</p>
          </div>
          <div className="text-center">
            <p className="text-2xl font-bold text-gray-900">{Math.round(lead.confidence * 100)}%</p>
            <p className="text-xs text-gray-500">ביטחון</p>
          </div>
          <div className="text-center">
            <span className="text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded-full font-medium">{lead.source_platform}</span>
            <p className="text-xs text-gray-500 mt-1">פלטפורמה</p>
          </div>
        </div>

        {/* Details */}
        <div className="flex flex-col gap-2">
          <Row label="טלפון" value={lead.phone_normalized ?? lead.phone} />
          <Row label="אימייל" value={lead.email} />
          <Row label="עיר" value={lead.event_location} />
          <Row label="תאריך אירוע" value={lead.event_date} />
          <Row label="פייסבוק" value={lead.facebook_url} />
          <Row label="אינסטגרם" value={lead.instagram_handle} />
          <Row label="תאריך גילוי" value={new Date(lead.discovered_at).toLocaleString('he-IL')} />
        </div>

        {/* Snippet */}
        {lead.raw_snippet && (
          <div className="mt-4">
            <p className="text-xs text-gray-500 mb-1">ציטוט מקורי</p>
            <p className="text-sm text-gray-700 bg-gray-50 rounded-lg p-3 leading-relaxed">{lead.raw_snippet}</p>
          </div>
        )}

        {/* Source link */}
        <a
          href={lead.source_url}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-4 block text-center text-sm text-blue-600 hover:underline"
        >
          ← פתח מקור
        </a>
      </div>
    </div>
  )
}
