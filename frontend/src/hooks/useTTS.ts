import { useState, useRef, useCallback } from 'react'

export type TTSState = 'idle' | 'loading' | 'playing' | 'error'

export function useTTS() {
  const [state, setState] = useState<TTSState>('idle')
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const abortRef = useRef<AbortController | null>(null)

  const speak = useCallback(async (text: string) => {
    // Stop any current playback
    stop()

    setState('loading')
    abortRef.current = new AbortController()

    try {
      const res = await fetch('/api/v1/voice/synthesize', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text }),
        signal: abortRef.current.signal,
      })

      if (res.status === 503) {
        // TTS disabled — silently do nothing
        setState('idle')
        return
      }

      if (!res.ok) throw new Error(`TTS error: ${res.status}`)

      const blob = await res.blob()
      const url = URL.createObjectURL(blob)

      const audio = new Audio(url)
      audioRef.current = audio

      audio.onplay  = () => setState('playing')
      audio.onended = () => { setState('idle'); URL.revokeObjectURL(url) }
      audio.onerror = () => { setState('error'); URL.revokeObjectURL(url) }

      await audio.play()
    } catch (err: any) {
      if (err.name === 'AbortError') {
        setState('idle')
      } else {
        console.warn('TTS failed (non-fatal):', err.message)
        setState('idle')   // Don't show error — TTS is optional
      }
    }
  }, [])

  const stop = useCallback(() => {
    abortRef.current?.abort()
    if (audioRef.current) {
      audioRef.current.pause()
      audioRef.current.currentTime = 0
      audioRef.current = null
    }
    setState('idle')
  }, [])

  return { state, speak, stop }
}
