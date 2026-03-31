import { NavLink } from 'react-router-dom'
import { LayoutDashboard, Rocket, BarChart2, Camera, Settings } from 'lucide-react'

const links = [
  { to: '/dashboard', label: 'דאשבורד', icon: LayoutDashboard },
  { to: '/run', label: 'הרצת סוכן', icon: Rocket },
  { to: '/analytics', label: 'אנליטיקה', icon: BarChart2 },
  { to: '/settings', label: 'הגדרות', icon: Settings },
]

export default function Nav() {
  return (
    <header className="bg-card border-b border-border sticky top-0 z-30 backdrop-blur-xl bg-opacity-80">
      <div className="max-w-7xl mx-auto px-4 md:px-8 flex items-center justify-between h-16">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-primary/10 flex items-center justify-center">
            <Camera className="w-5 h-5 text-primary" />
          </div>
          <div className="flex flex-col">
            <span className="text-base font-semibold text-foreground">לידים בת מצווה</span>
            <span className="text-xs text-muted-foreground hidden sm:block">מערכת ניהול לידים</span>
          </div>
        </div>
        <nav className="flex gap-1">
          {links.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200 ` +
                (isActive
                  ? 'bg-primary text-primary-foreground shadow-lg shadow-primary/25'
                  : 'text-muted-foreground hover:text-foreground hover:bg-secondary')
              }
            >
              <Icon size={16} />
              <span className="hidden sm:inline">{label}</span>
            </NavLink>
          ))}
        </nav>
      </div>
    </header>
  )
}
