import { useState } from 'react'
import type { Lead } from '../lib/types'
import LeadDetail from './LeadDetail'
import { Phone, MapPin, Calendar, ExternalLink } from 'lucide-react'

interface Props { leads: Lead[] }

const PLATFORM_COLORS: Record<string, string> = {
  ynet:          'bg-red-500/10 text-red-400 border-red-500/20',
  walla:         'bg-orange-500/10 text-orange-400 border-orange-500/20',
  facebook:      'bg-blue-500/10 text-blue-400 border-blue-500/20',
  instagram:     'bg-pink-500/10 text-pink-400 border-pink-500/20',
  'baby-center': 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
  tapuz:         'bg-yellow-500/10 text-yellow-400 border-yellow-500/20',
}

function Badge({ platform }: { platform: string }) {
  const cls = PLATFORM_COLORS[platform] ?? 'bg-muted text-muted-foreground border-border'
  return (
    <span className={`text-xs px-2.5 py-1 rounded-full font-medium border ${cls}`}>
      {platform}
    </span>
  )
}

function ScoreBar({ score }: { score: number }) {
  const pct = Math.min(100, score)
  const color = score >= 70 ? 'bg-success' : score >= 40 ? 'bg-warning' : 'bg-muted-foreground'
  return (
    <div className="flex items-center gap-3">
      <div className="w-20 h-2 bg-muted rounded-full overflow-hidden">
        <div className={`h-full ${color} transition-all duration-300`} style={{ width: `${pct}%` }} />
      </div>
      <span className={`text-sm font-semibold tabular-nums ${
        score >= 70 ? 'text-success' : score >= 40 ? 'text-warning' : 'text-muted-foreground'
      }`}>
        {Math.round(score)}
      </span>
    </div>
  )
}

export default function LeadTable({ leads }: Props) {
  const [selected, setSelected] = useState<Lead | null>(null)

  if (!leads.length) {
    return (
      <div className="bg-card rounded-xl border border-border p-16 text-center">
        <div className="flex flex-col items-center gap-3">
          <div className="w-12 h-12 rounded-full bg-muted flex items-center justify-center">
            <ExternalLink className="w-6 h-6 text-muted-foreground" />
          </div>
          <p className="text-muted-foreground">אין לידים - הרץ את הסוכן תחילה</p>
        </div>
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-4">
      {/* Mobile card list */}
      <div className="md:hidden flex flex-col gap-3">
        {leads.map(l => (
          <button
            key={l.id}
            onClick={() => setSelected(l)}
            className="bg-card rounded-xl border border-border p-5 text-right w-full hover:border-primary/50 hover:shadow-lg hover:shadow-primary/5 transition-all duration-200"
          >
            <div className="flex justify-between items-start mb-3">
              <span className="font-semibold text-foreground text-lg">{l.name ?? 'ללא שם'}</span>
              <ScoreBar score={l.score} />
            </div>
            <div className="flex flex-wrap gap-3 text-sm text-muted-foreground">
              {l.phone_normalized && (
                <span className="flex items-center gap-1.5">
                  <Phone size={14} />
                  <span className="font-mono">{l.phone_normalized}</span>
                </span>
              )}
              {l.event_location && (
                <span className="flex items-center gap-1.5">
                  <MapPin size={14} />
                  {l.event_location}
                </span>
              )}
              {l.event_date && (
                <span className="flex items-center gap-1.5">
                  <Calendar size={14} />
                  {l.event_date}
                </span>
              )}
            </div>
            <div className="mt-4">
              <Badge platform={l.source_platform} />
            </div>
          </button>
        ))}
      </div>

      {/* Desktop table */}
      <div className="hidden md:block bg-card rounded-xl border border-border overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-border">
              {['שם', 'טלפון', 'עיר', 'תאריך אירוע', 'ניקוד', 'פלטפורמה', 'תאריך גילוי'].map(h => (
                <th key={h} className="px-5 py-4 text-right text-xs font-semibold text-muted-foreground uppercase tracking-wider">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {leads.map(l => (
              <tr
                key={l.id}
                onClick={() => setSelected(l)}
                className="hover:bg-secondary/50 cursor-pointer transition-colors group"
              >
                <td className="px-5 py-4 font-medium text-foreground group-hover:text-primary transition-colors">
                  {l.name ?? 'ללא שם'}
                </td>
                <td className="px-5 py-4 text-primary font-mono text-xs">
                  {l.phone_normalized ?? l.phone ?? '-'}
                </td>
                <td className="px-5 py-4 text-muted-foreground">
                  {l.event_location ?? '-'}
                </td>
                <td className="px-5 py-4 text-muted-foreground">
                  {l.event_date ?? '-'}
                </td>
                <td className="px-5 py-4">
                  <ScoreBar score={l.score} />
                </td>
                <td className="px-5 py-4">
                  <Badge platform={l.source_platform} />
                </td>
                <td className="px-5 py-4 text-muted-foreground text-xs">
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
