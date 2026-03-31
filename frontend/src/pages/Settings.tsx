import { useState } from 'react'
import { api } from '../lib/api'
import { HardDrive, RefreshCw, CheckCircle2, XCircle, Loader2, Terminal, ChevronDown, ChevronUp } from 'lucide-react'

type ActionState = 'idle' | 'loading' | 'done' | 'error'

interface StepResult {
  step: string
  status: string
  id?: string
  value?: string
  detail?: string
}

export default function Settings() {
  const [volumeState, setVolumeState] = useState<ActionState>('idle')
  const [volumeSteps, setVolumeSteps] = useState<StepResult[]>([])
  const [volumeError, setVolumeError] = useState('')
  const [showVolumeLog, setShowVolumeLog] = useState(false)

  const [modelState, setModelState] = useState<ActionState>('idle')
  const [modelMsg, setModelMsg] = useState('')

  async function setupVolume() {
    setVolumeState('loading')
    setVolumeSteps([])
    setVolumeError('')
    try {
      const res = await fetch('/api/admin/setup-volume', { method: 'POST' }).then(r => r.json()) as {
        status: string
        detail?: string
        steps?: StepResult[]
      }
      if (res.status === 'error') {
        setVolumeState('error')
        setVolumeError(res.detail || 'שגיאה לא ידועה')
      } else {
        setVolumeState('done')
        setVolumeSteps(res.steps || [])
        setShowVolumeLog(true)
      }
    } catch (e) {
      setVolumeState('error')
      setVolumeError(String(e))
    }
  }

  async function refreshModel() {
    setModelState('loading')
    setModelMsg('')
    try {
      const res = await api.refreshModel()
      setModelState('done')
      setModelMsg(res.status === 'refreshed' ? 'המודל הורד מחדש בהצלחה' : 'המודל כבר עדכני')
    } catch {
      setModelState('error')
      setModelMsg('שגיאה בהורדה — בדוק לוגים')
    }
  }

  const stepLabel: Record<string, string> = {
    volume: 'יצירת Volume',
    var_HF_HOME: 'הגדרת HF_HOME',
    var_DATA_DIR: 'הגדרת DATA_DIR',
  }

  return (
    <div className="flex flex-col gap-8 max-w-xl mx-auto">
      <div>
        <h1 className="text-2xl font-bold text-foreground">הגדרות מערכת</h1>
        <p className="text-muted-foreground text-sm mt-1">ניהול תשתית Railway והגדרות מודל</p>
      </div>

      {/* Volume Setup Card */}
      <div className="bg-card rounded-xl border border-border overflow-hidden">
        <div className="p-6 border-b border-border flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-primary/10 flex items-center justify-center">
            <HardDrive size={18} className="text-primary" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-foreground">Railway Volume</h2>
            <p className="text-xs text-muted-foreground">אחסון קבוע — מודל HuggingFace + נתוני אפליקציה</p>
          </div>
        </div>

        <div className="p-6 flex flex-col gap-4">
          <div className="bg-muted/50 rounded-lg p-4 text-sm text-muted-foreground flex flex-col gap-1">
            <p>הסקריפט ייצור Volume ב-Railway ויגדיר:</p>
            <code className="text-xs bg-background rounded px-1 py-0.5 w-fit">HF_HOME=/data/hf_cache</code>
            <code className="text-xs bg-background rounded px-1 py-0.5 w-fit">DATA_DIR=/data/app</code>
            <p className="mt-1 text-xs">דרישה: <code className="bg-background px-1 rounded">RAILWAY_API_TOKEN</code> מוגדר ב-Railway Variables</p>
          </div>

          <button
            onClick={setupVolume}
            disabled={volumeState === 'loading'}
            className="flex items-center justify-center gap-2 py-3 bg-primary hover:bg-primary/90 disabled:bg-muted disabled:text-muted-foreground text-primary-foreground rounded-xl font-semibold transition-all"
          >
            {volumeState === 'loading' ? (
              <><Loader2 size={16} className="animate-spin" /> מגדיר Volume...</>
            ) : volumeState === 'done' ? (
              <><CheckCircle2 size={16} /> הוגדר בהצלחה!</>
            ) : volumeState === 'error' ? (
              <><XCircle size={16} /> נסה שוב</>
            ) : (
              <><HardDrive size={16} /> הגדר Volume ב-Railway</>
            )}
          </button>

          {volumeState === 'error' && volumeError && (
            <div className="bg-red-500/10 border border-red-500/20 rounded-lg p-3 text-sm text-red-400 flex items-start gap-2">
              <XCircle size={14} className="mt-0.5 shrink-0" />
              <span>{volumeError}</span>
            </div>
          )}

          {volumeSteps.length > 0 && (
            <div className="border border-border rounded-lg overflow-hidden">
              <button
                onClick={() => setShowVolumeLog(v => !v)}
                className="w-full flex items-center justify-between px-4 py-2.5 bg-muted/30 text-sm text-foreground hover:bg-muted/50 transition-colors"
              >
                <span className="flex items-center gap-2"><Terminal size={13} />פרטי הרצה</span>
                {showVolumeLog ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
              </button>
              {showVolumeLog && (
                <div className="px-4 py-3 flex flex-col gap-2">
                  {volumeSteps.map((s, i) => (
                    <div key={i} className="flex items-center gap-2 text-sm">
                      {s.status === 'error' ? (
                        <XCircle size={13} className="text-red-400 shrink-0" />
                      ) : (
                        <CheckCircle2 size={13} className="text-green-500 shrink-0" />
                      )}
                      <span className="text-foreground">{stepLabel[s.step] || s.step}</span>
                      {s.status === 'already_exists' && (
                        <span className="text-xs text-muted-foreground">(כבר קיים)</span>
                      )}
                      {s.value && (
                        <code className="text-xs text-muted-foreground ml-auto">{s.value}</code>
                      )}
                      {s.detail && (
                        <span className="text-xs text-red-400 ml-auto">{s.detail}</span>
                      )}
                    </div>
                  ))}
                  {volumeState === 'done' && (
                    <p className="text-xs text-muted-foreground mt-1 border-t border-border pt-2">
                      Deploy מחדש ב-Railway כדי שהשינויים ייכנסו לתוקף
                    </p>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Model Refresh Card */}
      <div className="bg-card rounded-xl border border-border overflow-hidden">
        <div className="p-6 border-b border-border flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-primary/10 flex items-center justify-center">
            <RefreshCw size={18} className="text-primary" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-foreground">מודל Embedding</h2>
            <p className="text-xs text-muted-foreground">paraphrase-multilingual-MiniLM-L12-v2</p>
          </div>
        </div>

        <div className="p-6 flex flex-col gap-4">
          <div className="bg-muted/50 rounded-lg p-4 text-sm text-muted-foreground">
            המודל מורד אוטומטית ב-deploy הראשון ונשמר ב-Volume לצמיתות.
            לחץ כאן אם HuggingFace פרסם עדכון למודל ורוצה לרענן.
          </div>

          <button
            onClick={refreshModel}
            disabled={modelState === 'loading'}
            className="flex items-center justify-center gap-2 py-3 bg-secondary hover:bg-secondary/80 disabled:opacity-50 text-secondary-foreground rounded-xl font-semibold transition-all border border-border"
          >
            {modelState === 'loading' ? (
              <><Loader2 size={16} className="animate-spin" /> מוריד מ-HuggingFace...</>
            ) : modelState === 'done' ? (
              <><CheckCircle2 size={16} className="text-green-500" /> {modelMsg}</>
            ) : modelState === 'error' ? (
              <><XCircle size={16} className="text-red-400" /> {modelMsg}</>
            ) : (
              <><RefreshCw size={16} /> רענן מודל מ-HuggingFace</>
            )}
          </button>
        </div>
      </div>
    </div>
  )
}
