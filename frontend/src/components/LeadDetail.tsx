import type { Lead } from '../lib/types'
import { X, Phone, Mail, MapPin, Calendar, ExternalLink } from 'lucide-react'

interface Props {
  lead: Lead
  onClose: () => void
}

function Row({ label, value, icon: Icon }: { label: string; value?: string | number | null; icon?: React.ElementType }) {
  if (!value && value !== 0) return null
  return (
    <div className="flex items-start gap-3 py-3 border-b border-border last:border-0">
      {Icon && (
        <div className="w-8 h-8 rounded-lg bg-primary/10 flex items-center justify-center shrink-0 mt-0.5">
          <Icon className="w-4 h-4 text-primary" />
        </div>
      )}
      <div className="flex flex-col gap-0.5 min-w-0">
        <span className="text-xs text-muted-foreground">{label}</span>
        <span className="text-sm text-foreground break-all">{value}</span>
      </div>
    </div>
  )
}

export default function LeadDetail({ lead, onClose }: Props) {
  return (
    <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center bg-background/80 backdrop-blur-sm" onClick={onClose}>
      <div
        className="bg-card w-full sm:max-w-lg rounded-t-2xl sm:rounded-2xl border border-border shadow-2xl shadow-black/50 max-h-[85vh] overflow-hidden flex flex-col"
        onClick={e => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex justify-between items-start p-6 border-b border-border">
          <div>
            <h2 className="text-xl font-bold text-foreground">{lead.name ?? 'ללא שם'}</h2>
            <p className="text-xs text-muted-foreground mt-1">ID: {lead.id}</p>
          </div>
          <button 
            onClick={onClose} 
            className="w-8 h-8 rounded-lg bg-secondary hover:bg-muted flex items-center justify-center text-muted-foreground hover:text-foreground transition-colors"
          >
            <X size={18} />
          </button>
        </div>

        {/* Score section */}
        <div className="p-6 border-b border-border bg-secondary/30">
          <div className="grid grid-cols-3 gap-4">
            <div className="text-center">
              <p className={`text-3xl font-bold ${
                lead.score >= 70 ? 'text-success' : lead.score >= 40 ? 'text-warning' : 'text-muted-foreground'
              }`}>
                {Math.round(lead.score)}
              </p>
              <p className="text-xs text-muted-foreground mt-1">ניקוד</p>
            </div>
            <div className="text-center">
              <p className="text-3xl font-bold text-foreground">{Math.round(lead.confidence * 100)}%</p>
              <p className="text-xs text-muted-foreground mt-1">ביטחון</p>
            </div>
            <div className="text-center">
              <span className="inline-block text-xs bg-primary/10 text-primary px-3 py-1.5 rounded-full font-medium border border-primary/20">
                {lead.source_platform}
              </span>
              <p className="text-xs text-muted-foreground mt-2">פלטפורמה</p>
            </div>
          </div>
        </div>

        {/* Details */}
        <div className="p-6 overflow-y-auto flex-1">
          <div className="flex flex-col">
            <Row label="טלפון" value={lead.phone_normalized ?? lead.phone} icon={Phone} />
            <Row label="אימייל" value={lead.email} icon={Mail} />
            <Row label="עיר" value={lead.event_location} icon={MapPin} />
            <Row label="תאריך אירוע" value={lead.event_date} icon={Calendar} />
            {lead.facebook_url && <Row label="פייסבוק" value={lead.facebook_url} icon={ExternalLink} />}
            {lead.instagram_handle && <Row label="אינסטגרם" value={lead.instagram_handle} icon={ExternalLink} />}
            <Row label="תאריך גילוי" value={new Date(lead.discovered_at).toLocaleString('he-IL')} icon={Calendar} />
          </div>

          {/* Snippet */}
          {lead.raw_snippet && (
            <div className="mt-6">
              <p className="text-xs font-medium text-muted-foreground mb-2">ציטוט מקורי</p>
              <p className="text-sm text-foreground bg-secondary rounded-xl p-4 leading-relaxed border border-border">
                {lead.raw_snippet}
              </p>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="p-6 border-t border-border">
          <a
            href={lead.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center justify-center gap-2 w-full py-3 bg-primary hover:bg-primary/90 text-primary-foreground rounded-xl font-medium transition-colors"
          >
            <ExternalLink size={16} />
            <span>פתח מקור</span>
          </a>
        </div>
      </div>
    </div>
  )
}
