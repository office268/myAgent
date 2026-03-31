import { useState } from 'react'
import type { Lead } from '../lib/types'
import LeadDetail from './LeadDetail'

interface Props { leads: Lead[] }

const PLATFORM_COLORS: Record<string, string> = {
  ynet:        'bg-red-100 text-red-700',
  walla:       'bg-orange-100 text-orange-700',
  facebook:    'bg-blue-100 text-blue-700',
  instagram:   'bg-pink-100 text-pink-700',
  'baby-center': 'bg-green-100 text-green-700',
  tapuz:       'bg-yellow-100 text-yellow-700',
}

function badge(platform: string) {
  const cls = PLATFORM_COLORS[platform] ?? 'bg-gray-100 text-gray-600'
  return <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${cls}`}>{platform}</span>
}

function scoreBar(score: number) {
  const pct = Math.min(100, score)
  const color = score >= 70 ? 'bg-green-500' : score >= 40 ? 'bg-yellow-400' : 'bg-gray-300'
  return (
    <div className="flex items-center gap-2">
      <div className="w-16 h-1.5 bg-gray-100 rounded-full overflow-hidden">
        <div className={`h-full ${color}`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs text-gray-600 w-6">{Math.round(score)}</span>
    </div>
  )
}

export default function LeadTable({ leads }: Props) {
  const [selected, setSelected] = useState<Lead | null>(null)

  if (!leads.length) {
    return <p className="text-center text-gray-400 py-16">אין לידים — הרץ את הסוכן תחילה</p>
  }

  return (
    <div className="flex flex-col gap-4">
      {/* Mobile card list */}
      <div className="md:hidden flex flex-col gap-3">
        {leads.map(l => (
          <button
            key={l.id}
            onClick={() => setSelected(l)}
            className="bg-white rounded-xl border border-gray-200 p-4 text-right w-full hover:border-blue-400 transition-colors"
          >
            <div className="flex justify-between items-start mb-1">
              <span className="font-semibold text-gray-900">{l.name ?? '–'}</span>
              {scoreBar(l.score)}
            </div>
            <div className="text-sm text-gray-500 flex gap-3 flex-wrap">
              {l.phone_normalized && <span>📞 {l.phone_normalized}</span>}
              {l.event_location && <span>📍 {l.event_location}</span>}
              {l.event_date && <span>📅 {l.event_date}</span>}
            </div>
            <div className="mt-2">{badge(l.source_platform)}</div>
          </button>
        ))}
      </div>

      {/* Desktop table */}
      <div className="hidden md:block overflow-x-auto rounded-xl border border-gray-200">
        <table className="w-full text-sm text-right">
          <thead className="bg-gray-50 text-gray-500 text-xs uppercase">
            <tr>
              {['שם', 'טלפון', 'עיר', 'תאריך אירוע', 'ניקוד', 'פלטפורמה', 'תאריך גילוי'].map(h => (
                <th key={h} className="px-4 py-3 font-medium">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {leads.map(l => (
              <tr
                key={l.id}
                onClick={() => setSelected(l)}
                className="hover:bg-blue-50 cursor-pointer transition-colors"
              >
                <td className="px-4 py-3 font-medium text-gray-900">{l.name ?? '–'}</td>
                <td className="px-4 py-3 text-blue-600 font-mono text-xs">{l.phone_normalized ?? l.phone ?? '–'}</td>
                <td className="px-4 py-3 text-gray-600">{l.event_location ?? '–'}</td>
                <td className="px-4 py-3 text-gray-600">{l.event_date ?? '–'}</td>
                <td className="px-4 py-3">{scoreBar(l.score)}</td>
                <td className="px-4 py-3">{badge(l.source_platform)}</td>
                <td className="px-4 py-3 text-gray-400 text-xs">
                  {new Date(l.discovered_at).toLocaleDateString('he-IL')}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Detail panel */}
      {selected && <LeadDetail lead={selected} onClose={() => setSelected(null)} />}
    </div>
  )
}
