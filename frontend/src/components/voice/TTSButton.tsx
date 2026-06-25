import { Volume2, VolumeX, Loader2 } from 'lucide-react'
import { useTTS } from '../../hooks/useTTS'
import { cn } from '../../lib/utils'

interface TTSButtonProps {
  text: string
  className?: string
}

export function TTSButton({ text, className }: TTSButtonProps) {
  const { state, speak, stop } = useTTS()

  const isPlaying = state === 'playing'
  const isLoading = state === 'loading'

  const handleClick = () => {
    if (isPlaying || isLoading) {
      stop()
    } else {
      speak(text)
    }
  }

  return (
    <button
      onClick={handleClick}
      title={isPlaying ? 'Stop speaking' : 'Read aloud'}
      className={cn(
        'transition-colors',
        isPlaying
          ? 'text-phoenix-accent'
          : 'text-phoenix-muted hover:text-phoenix-text',
        className,
      )}
    >
      {isLoading ? (
        <Loader2 size={13} className="animate-spin" />
      ) : isPlaying ? (
        <VolumeX size={13} />
      ) : (
        <Volume2 size={13} />
      )}
    </button>
  )
}
