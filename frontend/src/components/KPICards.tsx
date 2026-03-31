interface Props {
  total: number
  withPhone: number
  avgScore: number
  uniqueCities: number
}

function Card({ label, value, sub }: { label: string; value: string | number; sub?: string }) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-4 flex flex-col gap-1">
      <p className="text-xs text-gray-500">{label}</p>
      <p className="text-2xl font-bold text-gray-900">{value}</p>
      {sub && <p className="text-xs text-gray-400">{sub}</p>}
    </div>
  )
}

export default function KPICards({ total, withPhone, avgScore, uniqueCities }: Props) {
  const phonePct = total ? Math.round((withPhone / total) * 100) : 0
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
      <Card label="סה״כ לידים"    value={total} />
      <Card label="עם טלפון"       value={withPhone} sub={`${phonePct}%`} />
      <Card label="ניקוד ממוצע"   value={avgScore} />
      <Card label="ערים שונות"    value={uniqueCities} />
    </div>
  )
}
