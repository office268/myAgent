import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api'
import KPICards from '../components/KPICards'
import LeadTable from '../components/LeadTable'
import { Download, Filter, Search } from 'lucide-react'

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
    <div className="flex flex-col gap-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-foreground">דאשבורד לידים</h1>
          <p className="text-muted-foreground text-sm mt-1">ניהול ומעקב אחר לידים פוטנציאליים</p>
        </div>
        
        {/* Export buttons */}
        <div className="flex gap-2">
          <a
            href={api.exportUrl('csv', { min_score: minScore || undefined, platform: platform || undefined, city: city || undefined })}
            className="flex items-center gap-2 text-sm px-4 py-2 rounded-lg border border-border bg-card text-foreground hover:bg-secondary transition-colors"
          >
            <Download size={16} />
            <span>CSV</span>
          </a>
          <a
            href={api.exportUrl('json', { min_score: minScore || undefined, platform: platform || undefined, city: city || undefined })}
            className="flex items-center gap-2 text-sm px-4 py-2 rounded-lg border border-border bg-card text-foreground hover:bg-secondary transition-colors"
          >
            <Download size={16} />
            <span>JSON</span>
          </a>
        </div>
      </div>

      {/* KPI Cards */}
      {stats && (
        <KPICards
          total={stats.total}
          withPhone={stats.with_phone}
          avgScore={avgScore}
          uniqueCities={stats.unique_cities}
        />
      )}

      {/* Filters */}
      <div className="bg-card rounded-xl border border-border p-5">
        <div className="flex items-center gap-2 mb-4">
          <Filter size={16} className="text-muted-foreground" />
          <span className="text-sm font-medium text-foreground">סינון לידים</span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="flex flex-col gap-2">
            <label className="text-xs font-medium text-muted-foreground">ניקוד מינימלי</label>
            <input
              type="number"
              min={0} max={100}
              value={minScore || ''}
              onChange={e => setMinScore(Number(e.target.value))}
              placeholder="0"
              className="bg-input border border-border rounded-lg px-4 py-2.5 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary transition-all"
            />
          </div>
          <div className="flex flex-col gap-2">
            <label className="text-xs font-medium text-muted-foreground">פלטפורמה</label>
            <select
              value={platform}
              onChange={e => setPlatform(e.target.value)}
              className="bg-input border border-border rounded-lg px-4 py-2.5 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary transition-all"
            >
              {PLATFORMS.map(p => <option key={p} value={p}>{p || 'הכל'}</option>)}
            </select>
          </div>
          <div className="flex flex-col gap-2">
            <label className="text-xs font-medium text-muted-foreground">עיר</label>
            <div className="relative">
              <Search size={16} className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
              <input
                type="text"
                value={city}
                onChange={e => setCity(e.target.value)}
                placeholder="חיפוש עיר..."
                className="w-full bg-input border border-border rounded-lg pr-10 pl-4 py-2.5 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary transition-all"
              />
            </div>
          </div>
          <div className="flex items-end">
            <label className="flex items-center gap-3 cursor-pointer select-none bg-input border border-border rounded-lg px-4 py-2.5 w-full hover:border-primary/50 transition-colors">
              <input
                type="checkbox"
                checked={hasPhone}
                onChange={e => setHasPhone(e.target.checked)}
                className="w-4 h-4 rounded border-border bg-input text-primary focus:ring-primary/50"
              />
              <span className="text-sm text-foreground">עם טלפון בלבד</span>
            </label>
          </div>
        </div>
      </div>

      {/* Leads Table */}
      {isLoading ? (
        <div className="flex items-center justify-center py-20">
          <div className="flex flex-col items-center gap-3">
            <div className="w-8 h-8 border-2 border-primary border-t-transparent rounded-full animate-spin" />
            <span className="text-muted-foreground text-sm">טוען לידים...</span>
          </div>
        </div>
      ) : (
        <LeadTable leads={leads} />
      )}
    </div>
  )
}
