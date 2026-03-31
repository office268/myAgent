import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api'
import KPICards from '../components/KPICards'
import LeadTable from '../components/LeadTable'

const PLATFORMS = ['', 'ynet', 'walla', 'facebook', 'instagram', 'baby-center', 'tapuz']

export default function Dashboard() {
  const [minScore, setMinScore] = useState(0)
  const [platform, setPlatform] = useState('')
  const [city, setCity] = useState('')
  const [hasPhone, setHasPhone] = useState(false)

  const { data: stats } = useQuery({
    queryKey: ['stats'],
    queryFn: api.getStats,
    refetchInterval: 10_000,
  })

  const { data: leads = [], isLoading } = useQuery({
    queryKey: ['leads', minScore, platform, city, hasPhone],
    queryFn: () => api.getLeads({ min_score: minScore || undefined, platform: platform || undefined, city: city || undefined, has_phone: hasPhone || undefined }),
    refetchInterval: 10_000,
  })

  const avgScore = stats ? Math.round(stats.avg_score) : 0

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-xl font-bold text-gray-800">דאשבורד לידים</h1>

      {stats && (
        <KPICards
          total={stats.total}
          withPhone={stats.with_phone}
          avgScore={avgScore}
          uniqueCities={stats.unique_cities}
        />
      )}

      {/* Filters */}
      <div className="bg-white rounded-xl border border-gray-200 p-4 grid grid-cols-2 md:grid-cols-4 gap-3">
        <div className="flex flex-col gap-1">
          <label className="text-xs text-gray-500">ניקוד מינימלי</label>
          <input
            type="number"
            min={0} max={100}
            value={minScore || ''}
            onChange={e => setMinScore(Number(e.target.value))}
            placeholder="0"
            className="border border-gray-200 rounded-lg px-3 py-1.5 text-sm"
          />
        </div>
        <div className="flex flex-col gap-1">
          <label className="text-xs text-gray-500">פלטפורמה</label>
          <select
            value={platform}
            onChange={e => setPlatform(e.target.value)}
            className="border border-gray-200 rounded-lg px-3 py-1.5 text-sm"
          >
            {PLATFORMS.map(p => <option key={p} value={p}>{p || 'הכל'}</option>)}
          </select>
        </div>
        <div className="flex flex-col gap-1">
          <label className="text-xs text-gray-500">עיר</label>
          <input
            type="text"
            value={city}
            onChange={e => setCity(e.target.value)}
            placeholder="תל אביב..."
            className="border border-gray-200 rounded-lg px-3 py-1.5 text-sm"
          />
        </div>
        <div className="flex items-end gap-2 pb-1">
          <label className="flex items-center gap-2 text-sm cursor-pointer select-none">
            <input
              type="checkbox"
              checked={hasPhone}
              onChange={e => setHasPhone(e.target.checked)}
              className="w-4 h-4"
            />
            <span className="text-gray-700">עם טלפון בלבד</span>
          </label>
        </div>
      </div>

      {/* Export row */}
      <div className="flex gap-2 justify-end">
        <a
          href={api.exportUrl('csv', { min_score: minScore || undefined, platform: platform || undefined, city: city || undefined })}
          className="text-sm px-3 py-1.5 rounded-lg border border-gray-200 hover:bg-gray-50 transition-colors"
        >
          ↓ CSV
        </a>
        <a
          href={api.exportUrl('json', { min_score: minScore || undefined, platform: platform || undefined, city: city || undefined })}
          className="text-sm px-3 py-1.5 rounded-lg border border-gray-200 hover:bg-gray-50 transition-colors"
        >
          ↓ JSON
        </a>
      </div>

      {isLoading ? (
        <div className="text-center text-gray-400 py-16">טוען...</div>
      ) : (
        <LeadTable leads={leads} />
      )}
    </div>
  )
}
