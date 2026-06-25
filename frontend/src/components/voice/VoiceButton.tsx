import { Mic, MicOff, Loader2, Square } from 'lucide-react'
import { useVoiceRecorder, type RecordingState } from '../../hooks/useVoiceRecorder'
import { cn } from '../../lib/utils'

interface VoiceButtonProps {
  onTranscript: (text: string) => void
  disabled?: boolean
  className?: string
}

function formatDuration(ms: number): string {
  const s = Math.floor(ms / 1000)
  const m = Math.floor(s / 60)
  return `${m}:${String(s % 60).padStart(2, '0')}`
}

export function VoiceButton({ onTranscript, disabled, className }: VoiceButtonProps) {
  const { state, waveform, durationMs, errorMsg, start, stop, cancel } = useVoiceRecorder({
    onTranscript,
    maxDurationMs: 60000,
  })

  const isRecording = state === 'recording'
  const isProcessing = state === 'processing'
  const isError = state === 'error'

  if (isRecording) {
    return (
      <div className={cn('flex items-center gap-2', className)}>
        {/* Waveform visualizer */}
        <div className="flex items-center gap-0.5 h-6">
          {waveform.bars.map((amp, i) => (
            <div
              key={i}
              className="w-0.5 rounded-full bg-phoenix-accent transition-all duration-75"
              style={{ height: `${Math.max(4, amp * 24)}px` }}
            />
          ))}
        </div>

        {/* Duration */}
        <span className="text-xs text-phoenix-accent font-mono min-w-8">
          {formatDuration(durationMs)}
        </span>

        {/* Stop button */}
        <button
          onClick={stop}
          className="w-8 h-8 rounded-full bg-phoenix-accent flex items-center justify-center text-white hover:bg-phoenix-accent/90 transition-colors flex-shrink-0 animate-pulse-glow"
          title="Stop recording"
        >
          <Square size={12} fill="white" />
        </button>

        {/* Cancel */}
        <button
          onClick={cancel}
          className="w-7 h-7 rounded-full bg-phoenix-border flex items-center justify-center text-phoenix-muted hover:text-phoenix-error transition-colors flex-shrink-0"
          title="Cancel"
        >
          <MicOff size={13} />
        </button>
      </div>
    )
  }

  if (isProcessing) {
    return (
      <div className={cn('flex items-center gap-2', className)}>
        <Loader2 size={16} className="text-phoenix-accent animate-spin" />
        <span className="text-xs text-phoenix-muted">Transcribing…</span>
      </div>
    )
  }

  return (
    <button
      onClick={start}
      disabled={disabled || isProcessing}
      title={isError ? (errorMsg ?? 'Voice input error') : 'Hold to record (click to start)'}
      className={cn(
        'flex-shrink-0 transition-all duration-150',
        isError ? 'text-phoenix-error' : 'text-phoenix-muted hover:text-phoenix-accent',
        disabled && 'opacity-40 cursor-not-allowed',
        className,
      )}
    >
      <Mic size={18} />
    </button>
  )
}
