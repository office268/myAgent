import { Users, Phone, TrendingUp, MapPin } from 'lucide-react'

interface Props {
  total: number
  withPhone: number
  avgScore: number
  uniqueCities: number
}

function Card({ 
  label, 
  value, 
  sub, 
  icon: Icon,
  trend 
}: { 
  label: string
  value: string | number
  sub?: string
  icon: React.ElementType
  trend?: 'up' | 'down' | 'neutral'
}) {
  return (
    <div className="bg-card rounded-xl border border-border p-5 flex flex-col gap-3 hover:border-primary/30 transition-colors duration-200">
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium text-muted-foreground">{label}</p>
        <div className="w-9 h-9 rounded-lg bg-primary/10 flex items-center justify-center">
          <Icon className="w-4 h-4 text-primary" />
        </div>
      </div>
      <div className="flex items-end gap-2">
        <p className="text-3xl font-bold text-foreground tracking-tight">{value}</p>
        {sub && (
          <span className={`text-sm font-medium mb-1 ${
            trend === 'up' ? 'text-success' : 
            trend === 'down' ? 'text-destructive' : 
            'text-muted-foreground'
          }`}>
            {sub}
          </span>
        )}
      </div>
    </div>
  )
}

export default function KPICards({ total, withPhone, avgScore, uniqueCities }: Props) {
  const phonePct = total ? Math.round((withPhone / total) * 100) : 0
  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
      <Card 
        label="סה״כ לידים" 
        value={total.toLocaleString('he-IL')} 
        icon={Users} 
      />
      <Card 
        label="עם טלפון" 
        value={withPhone.toLocaleString('he-IL')} 
        sub={`${phonePct}%`} 
        icon={Phone}
        trend={phonePct > 50 ? 'up' : 'neutral'}
      />
      <Card 
        label="ניקוד ממוצע" 
        value={avgScore} 
        icon={TrendingUp}
        trend={avgScore >= 70 ? 'up' : avgScore >= 40 ? 'neutral' : 'down'}
      />
      <Card 
        label="ערים שונות" 
        value={uniqueCities} 
        icon={MapPin} 
      />
    </div>
  )
}
