import { useQuery } from '@tanstack/react-query'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend
} from 'recharts'
import { api } from '../lib/api'
import { PieChartIcon, BarChart3, MapPin, Loader2 } from 'lucide-react'

const PIE_COLORS = ['#8b5cf6', '#f97316', '#ec4899', '#22c55e', '#eab308', '#3b82f6', '#14b8a6']

const CustomTooltip = ({ active, payload, label }: { active?: boolean; payload?: Array<{ value: number }>; label?: string }) => {
  if (active && payload && payload.length) {
    return (
      <div className="bg-popover border border-border rounded-lg px-3 py-2 shadow-xl">
        <p className="text-sm font-medium text-foreground">{label}</p>
        <p className="text-sm text-primary">{payload[0].value}</p>
      </div>
    )
  }
  return null
}

export default function Analytics() {
  const { data: stats, isLoading } = useQuery({
    queryKey: ['stats'],
    queryFn: api.getStats,
    refetchInterval: 15_000,
  })

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-20">
        <div className="flex flex-col items-center gap-3">
          <Loader2 className="w-8 h-8 text-primary animate-spin" />
          <span className="text-muted-foreground text-sm">טוען נתונים...</span>
        </div>
      </div>
    )
  }
  
  if (!stats) return null

  const platformData = Object.entries(stats.by_platform).map(([name, value]) => ({ name, value }))
  const citiesData = Object.entries(stats.top_cities)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 8)
    .map(([name, value]) => ({ name, value }))
  const scoreBuckets = Object.entries(stats.score_buckets).map(([name, value]) => ({ name, value }))

  return (
    <div className="flex flex-col gap-8">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-foreground">אנליטיקה</h1>
        <p className="text-muted-foreground text-sm mt-1">סקירה כללית של נתוני הלידים</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Platform pie */}
        <div className="bg-card rounded-xl border border-border overflow-hidden">
          <div className="flex items-center gap-2 px-5 py-4 border-b border-border">
            <PieChartIcon size={16} className="text-primary" />
            <h2 className="text-sm font-semibold text-foreground">לידים לפי פלטפורמה</h2>
          </div>
          <div className="p-5">
            {platformData.length > 0 ? (
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie 
                    data={platformData} 
                    dataKey="value" 
                    nameKey="name" 
                    cx="50%" 
                    cy="50%" 
                    outerRadius={90}
                    innerRadius={50}
                    strokeWidth={0}
                    label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                    labelLine={{ stroke: 'hsl(var(--muted-foreground))' }}
                  >
                    {platformData.map((_, i) => (
                      <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip content={<CustomTooltip />} />
                  <Legend 
                    wrapperStyle={{ paddingTop: '20px' }}
                    formatter={(value) => <span className="text-muted-foreground text-xs">{value}</span>}
                  />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex items-center justify-center h-[250px]">
                <p className="text-muted-foreground text-sm">אין נתונים</p>
              </div>
            )}
          </div>
        </div>

        {/* Score distribution */}
        <div className="bg-card rounded-xl border border-border overflow-hidden">
          <div className="flex items-center gap-2 px-5 py-4 border-b border-border">
            <BarChart3 size={16} className="text-primary" />
            <h2 className="text-sm font-semibold text-foreground">התפלגות ניקוד</h2>
          </div>
          <div className="p-5">
            {scoreBuckets.length > 0 ? (
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={scoreBuckets} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <XAxis 
                    dataKey="name" 
                    tick={{ fontSize: 11, fill: 'hsl(var(--muted-foreground))' }}
                    axisLine={{ stroke: 'hsl(var(--border))' }}
                    tickLine={{ stroke: 'hsl(var(--border))' }}
                  />
                  <YAxis 
                    tick={{ fontSize: 11, fill: 'hsl(var(--muted-foreground))' }}
                    axisLine={{ stroke: 'hsl(var(--border))' }}
                    tickLine={{ stroke: 'hsl(var(--border))' }}
                  />
                  <Tooltip content={<CustomTooltip />} cursor={{ fill: 'hsl(var(--muted) / 0.3)' }} />
                  <Bar dataKey="value" fill="hsl(var(--primary))" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex items-center justify-center h-[250px]">
                <p className="text-muted-foreground text-sm">אין נתונים</p>
              </div>
            )}
          </div>
        </div>

        {/* Top cities */}
        <div className="bg-card rounded-xl border border-border overflow-hidden lg:col-span-2">
          <div className="flex items-center gap-2 px-5 py-4 border-b border-border">
            <MapPin size={16} className="text-primary" />
            <h2 className="text-sm font-semibold text-foreground">ערים מובילות</h2>
          </div>
          <div className="p-5">
            {citiesData.length > 0 ? (
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={citiesData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <XAxis 
                    dataKey="name" 
                    tick={{ fontSize: 11, fill: 'hsl(var(--muted-foreground))' }}
                    axisLine={{ stroke: 'hsl(var(--border))' }}
                    tickLine={{ stroke: 'hsl(var(--border))' }}
                  />
                  <YAxis 
                    tick={{ fontSize: 11, fill: 'hsl(var(--muted-foreground))' }}
                    axisLine={{ stroke: 'hsl(var(--border))' }}
                    tickLine={{ stroke: 'hsl(var(--border))' }}
                  />
                  <Tooltip content={<CustomTooltip />} cursor={{ fill: 'hsl(var(--muted) / 0.3)' }} />
                  <Bar dataKey="value" fill="hsl(var(--success))" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex items-center justify-center h-[220px]">
                <p className="text-muted-foreground text-sm">אין נתונים</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
