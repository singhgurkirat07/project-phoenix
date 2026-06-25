import { useState, useEffect } from 'react'
import { CheckCircle2, XCircle, Loader2, ChevronRight, Flame, Terminal, Download } from 'lucide-react'
import { settingsApi } from '../../api/agents'
import { useLocalStorage } from '../../hooks'
import { cn } from '../../lib/utils'

interface OnboardingProps {
  onComplete: () => void
}

type StepStatus = 'pending' | 'checking' | 'ok' | 'error'

interface Step {
  id: string
  title: string
  description: string
  status: StepStatus
  detail?: string
}

export function OnboardingWizard({ onComplete }: OnboardingProps) {
  const [, setOnboarded] = useLocalStorage('phoenix_onboarded', false)
  const [steps, setSteps] = useState<Step[]>([
    {
      id: 'ollama',
      title: 'Ollama is running',
      description: 'Phoenix needs Ollama to run AI models locally.',
      status: 'pending',
    },
    {
      id: 'model',
      title: 'A language model is available',
      description: 'At least one model must be installed.',
      status: 'pending',
    },
  ])
  const [checking, setChecking] = useState(false)
  const [allOk, setAllOk] = useState(false)
  const [health, setHealth] = useState<any>(null)

  const updateStep = (id: string, patch: Partial<Step>) =>
    setSteps((prev) => prev.map((s) => s.id === id ? { ...s, ...patch } : s))

  const runChecks = async () => {
    setChecking(true)
    updateStep('ollama', { status: 'checking' })
    updateStep('model', { status: 'pending' })

    try {
      const h = await settingsApi.health()
      setHealth(h)

      if (h.ollama.connected) {
        updateStep('ollama', { status: 'ok', detail: h.ollama.url })
      } else {
        updateStep('ollama', {
          status: 'error',
          detail: `Cannot reach ${h.ollama.url}. Run: ollama serve`,
        })
        setChecking(false)
        return
      }

      updateStep('model', { status: 'checking' })
      if (h.ollama.models?.length > 0) {
        updateStep('model', {
          status: 'ok',
          detail: `${h.ollama.models.length} model(s): ${h.ollama.models.slice(0, 3).join(', ')}`,
        })
        setAllOk(true)
      } else {
        updateStep('model', {
          status: 'error',
          detail: 'No models installed. Run: ollama pull qwen3:8b',
        })
      }
    } catch (e) {
      updateStep('ollama', { status: 'error', detail: 'Backend not reachable' })
    } finally {
      setChecking(false)
    }
  }

  useEffect(() => { runChecks() }, [])

  const handleComplete = () => {
    setOnboarded(true)
    onComplete()
  }

  const StatusIcon = ({ status }: { status: StepStatus }) => {
    switch (status) {
      case 'ok':       return <CheckCircle2 size={20} className="text-phoenix-success flex-shrink-0" />
      case 'error':    return <XCircle size={20} className="text-phoenix-error flex-shrink-0" />
      case 'checking': return <Loader2 size={20} className="text-phoenix-accent animate-spin flex-shrink-0" />
      default:         return <div className="w-5 h-5 rounded-full border-2 border-phoenix-border flex-shrink-0" />
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-phoenix-bg">
      <div className="w-full max-w-lg mx-4 animate-fade-in">
        {/* Logo */}
        <div className="flex flex-col items-center mb-8">
          <div className="w-16 h-16 rounded-2xl bg-phoenix-accent/15 border border-phoenix-accent/30 flex items-center justify-center text-3xl mb-4 animate-pulse-glow">
            🔥
          </div>
          <h1 className="text-2xl font-bold text-phoenix-text">Welcome to Phoenix</h1>
          <p className="text-sm text-phoenix-muted mt-2 text-center">
            Your local-first AI operating system. Let's make sure everything is set up correctly.
          </p>
        </div>

        {/* Checks */}
        <div className="bg-phoenix-surface border border-phoenix-border rounded-2xl p-5 mb-4 space-y-4">
          <h2 className="text-sm font-semibold text-phoenix-text">System Requirements</h2>
          {steps.map((step) => (
            <div key={step.id} className="flex items-start gap-3">
              <StatusIcon status={step.status} />
              <div>
                <p className={cn(
                  'text-sm font-medium',
                  step.status === 'ok' ? 'text-phoenix-text' :
                  step.status === 'error' ? 'text-phoenix-error' : 'text-phoenix-muted',
                )}>
                  {step.title}
                </p>
                <p className="text-xs text-phoenix-muted mt-0.5">{step.description}</p>
                {step.detail && (
                  <p className={cn(
                    'text-xs font-mono mt-1',
                    step.status === 'error' ? 'text-phoenix-error' : 'text-phoenix-success',
                  )}>
                    {step.detail}
                  </p>
                )}
              </div>
            </div>
          ))}
        </div>

        {/* Model install guide if needed */}
        {steps.find((s) => s.id === 'model')?.status === 'error' && (
          <div className="bg-phoenix-surface border border-phoenix-border rounded-2xl p-5 mb-4">
            <h3 className="text-sm font-semibold text-phoenix-text mb-3 flex items-center gap-2">
              <Terminal size={14} className="text-phoenix-accent" />
              Install a model
            </h3>
            <p className="text-xs text-phoenix-muted mb-3">Run one of these in your terminal:</p>
            {[
              { cmd: 'ollama pull qwen3:8b', label: 'Qwen3 8B (recommended, ~5GB)' },
              { cmd: 'ollama pull llama3.1:8b', label: 'Llama 3.1 8B (~5GB)' },
              { cmd: 'ollama pull gemma2:9b', label: 'Gemma 2 9B (~5GB)' },
            ].map(({ cmd, label }) => (
              <div key={cmd} className="flex items-center gap-2 mb-2">
                <code className="flex-1 bg-phoenix-bg border border-phoenix-border rounded-lg px-3 py-1.5 text-xs text-phoenix-accent font-mono">
                  {cmd}
                </code>
                <span className="text-xs text-phoenix-muted w-36 flex-shrink-0">{label}</span>
              </div>
            ))}
          </div>
        )}

        {/* Actions */}
        <div className="flex gap-3">
          <button
            onClick={runChecks}
            disabled={checking}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-phoenix-surface border border-phoenix-border text-sm text-phoenix-muted hover:text-phoenix-text transition-colors disabled:opacity-50"
          >
            {checking ? <Loader2 size={14} className="animate-spin" /> : <Download size={14} />}
            Re-check
          </button>
          <button
            onClick={handleComplete}
            disabled={!allOk && !checking}
            className={cn(
              'flex-1 flex items-center justify-center gap-2 py-2.5 rounded-xl text-sm font-medium transition-all',
              allOk
                ? 'bg-phoenix-accent text-white hover:bg-phoenix-accent/90'
                : 'bg-phoenix-border text-phoenix-muted cursor-not-allowed opacity-50',
            )}
          >
            {allOk ? (
              <>Enter Phoenix <ChevronRight size={15} /></>
            ) : (
              'Fix issues above to continue'
            )}
          </button>
        </div>

        {/* Skip link */}
        <p className="text-center mt-3">
          <button
            onClick={handleComplete}
            className="text-xs text-phoenix-muted/50 hover:text-phoenix-muted transition-colors"
          >
            Skip setup (some features may not work)
          </button>
        </p>
      </div>
    </div>
  )
}
