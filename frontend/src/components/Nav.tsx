import { NavLink } from 'react-router-dom'
import { LayoutDashboard, Rocket, BarChart2 } from 'lucide-react'

const links = [
  { to: '/dashboard', label: 'דאשבורד',  icon: LayoutDashboard },
  { to: '/run',       label: 'הרצת סוכן', icon: Rocket },
  { to: '/analytics', label: 'אנליטיקה',  icon: BarChart2 },
]

export default function Nav() {
  return (
    <header className="bg-white border-b border-gray-200 sticky top-0 z-30">
      <div className="max-w-7xl mx-auto px-4 flex items-center justify-between h-14">
        <span className="text-lg font-bold text-gray-800">📸 לידים בת מצווה</span>
        <nav className="flex gap-1">
          {links.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ` +
                (isActive
                  ? 'bg-blue-600 text-white'
                  : 'text-gray-600 hover:bg-gray-100')
              }
            >
              <Icon size={15} />
              <span className="hidden sm:inline">{label}</span>
            </NavLink>
          ))}
        </nav>
      </div>
    </header>
  )
}
