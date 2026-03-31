import { useQuery } from '@tanstack/react-query'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend
} from 'recharts'
import { api } from '../lib/api'

const PIE_COLORS = ['#3b82f6', '#f97316', '#ec4899', '#22c55e', '#eab308', '#6366f1', '#14b8a6']

export default function Analytics() {
  const { data: stats, isLoading } = useQuery({
    queryKey: ['stats'],
    queryFn: api.getStats,
    refetchInterval: 15_000,
  })

  if (isLoading) return <div className="text-center text-gray-400 py-16">טוען...</div>
  if (!stats) return null

  const platformData = Object.entries(stats.by_platform).map(([name, value]) => ({ name, value }))
  const citiesData = Object.entries(stats.top_cities)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 8)
    .map(([name, value]) => ({ name, value }))
  const scoreBuckets = Object.entries(stats.score_buckets).map(([name, value]) => ({ name, value }))

  return (
    <div className="flex flex-col gap-8">
      <h1 className="text-xl font-bold text-gray-800">אנליטיקה</h1>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Platform pie */}
        <div className="bg-white rounded-xl border border-gray-200 p-4">
          <h2 className="text-sm font-semibold text-gray-700 mb-4">לידים לפי פלטפורמה</h2>
          {platformData.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie data={platformData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label>
                  {platformData.map((_, i) => (
                    <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-gray-400 text-sm text-center py-12">אין נתונים</p>
          )}
        </div>

        {/* Score distribution */}
        <div className="bg-white rounded-xl border border-gray-200 p-4">
          <h2 className="text-sm font-semibold text-gray-700 mb-4">התפלגות ניקוד</h2>
          {scoreBuckets.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={scoreBuckets} margin={{ top: 0, right: 8, left: -20, bottom: 0 }}>
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="value" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-gray-400 text-sm text-center py-12">אין נתונים</p>
          )}
        </div>

        {/* Top cities */}
        <div className="bg-white rounded-xl border border-gray-200 p-4 md:col-span-2">
          <h2 className="text-sm font-semibold text-gray-700 mb-4">ערים מובילות</h2>
          {citiesData.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={citiesData} margin={{ top: 0, right: 8, left: -20, bottom: 0 }}>
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="value" fill="#22c55e" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-gray-400 text-sm text-center py-12">אין נתונים</p>
          )}
        </div>
      </div>
    </div>
  )
}
