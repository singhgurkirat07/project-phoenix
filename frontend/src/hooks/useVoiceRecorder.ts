import { useState, useRef, useCallback, useEffect } from 'react'

export type RecordingState = 'idle' | 'recording' | 'processing' | 'error'

interface VoiceRecorderOptions {
  onTranscript: (text: string) => void
  onError?: (err: string) => void
  maxDurationMs?: number
}

interface WaveformData {
  bars: number[]   // 0–1 amplitude values for each bar
}

export function useVoiceRecorder({
  onTranscript,
  onError,
  maxDurationMs = 60000,
}: VoiceRecorderOptions) {
  const [state, setState] = useState<RecordingState>('idle')
  const [waveform, setWaveform] = useState<WaveformData>({ bars: Array(20).fill(0) })
  const [durationMs, setDurationMs] = useState(0)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)

  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const chunksRef = useRef<Blob[]>([])
  const analyserRef = useRef<AnalyserNode | null>(null)
  const animFrameRef = useRef<number | null>(null)
  const startTimeRef = useRef<number>(0)
  const durationTimerRef = useRef<ReturnType<typeof setInterval> | null>(null)
  const maxTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const streamRef = useRef<MediaStream | null>(null)

  // Animate waveform while recording
  const animateWaveform = useCallback(() => {
    if (!analyserRef.current) return
    const analyser = analyserRef.current
    const dataArray = new Uint8Array(analyser.frequencyBinCount)
    analyser.getByteFrequencyData(dataArray)

    // Sample 20 evenly-spaced bars from frequency data
    const bars: number[] = []
    const step = Math.floor(dataArray.length / 20)
    for (let i = 0; i < 20; i++) {
      bars.push(dataArray[i * step] / 255)
    }
    setWaveform({ bars })
    animFrameRef.current = requestAnimationFrame(animateWaveform)
  }, [])

  const start = useCallback(async () => {
    setErrorMsg(null)
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      streamRef.current = stream

      // Set up Web Audio analyser for waveform visualization
      const ctx = new AudioContext()
      const source = ctx.createMediaStreamSource(stream)
      const analyser = ctx.createAnalyser()
      analyser.fftSize = 256
      source.connect(analyser)
      analyserRef.current = analyser

      // Set up MediaRecorder
      const mimeType = getSupportedMimeType()
      const recorder = new MediaRecorder(stream, { mimeType })
      mediaRecorderRef.current = recorder
      chunksRef.current = []

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data)
      }

      recorder.onstop = async () => {
        const blob = new Blob(chunksRef.current, { type: mimeType })
        await sendToBackend(blob, mimeType)
      }

      recorder.start(100)  // collect chunks every 100ms
      startTimeRef.current = Date.now()
      setState('recording')

      // Duration counter
      durationTimerRef.current = setInterval(() => {
        setDurationMs(Date.now() - startTimeRef.current)
      }, 100)

      // Max duration safeguard
      maxTimerRef.current = setTimeout(() => stop(), maxDurationMs)

      // Start waveform animation
      animateWaveform()

    } catch (err: any) {
      const msg = err.name === 'NotAllowedError'
        ? 'Microphone access denied. Check browser permissions.'
        : `Microphone error: ${err.message}`
      setErrorMsg(msg)
      setState('error')
      onError?.(msg)
    }
  }, [animateWaveform, maxDurationMs, onError])

  const stop = useCallback(() => {
    if (mediaRecorderRef.current?.state === 'recording') {
      mediaRecorderRef.current.stop()
    }
    streamRef.current?.getTracks().forEach((t) => t.stop())
    if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current)
    if (durationTimerRef.current) clearInterval(durationTimerRef.current)
    if (maxTimerRef.current) clearTimeout(maxTimerRef.current)
    setWaveform({ bars: Array(20).fill(0) })
    setState('processing')
  }, [])

  const cancel = useCallback(() => {
    if (mediaRecorderRef.current?.state === 'recording') {
      mediaRecorderRef.current.ondataavailable = null
      mediaRecorderRef.current.onstop = null
      mediaRecorderRef.current.stop()
    }
    streamRef.current?.getTracks().forEach((t) => t.stop())
    if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current)
    if (durationTimerRef.current) clearInterval(durationTimerRef.current)
    if (maxTimerRef.current) clearTimeout(maxTimerRef.current)
    setWaveform({ bars: Array(20).fill(0) })
    setDurationMs(0)
    setState('idle')
  }, [])

  const sendToBackend = async (blob: Blob, mimeType: string) => {
    try {
      const formData = new FormData()
      formData.append('audio', blob, `recording${mimeTypeToExt(mimeType)}`)

      const res = await fetch('/api/v1/voice/transcribe', {
        method: 'POST',
        body: formData,
      })

      if (!res.ok) {
        const err = await res.json().catch(() => ({}))
        throw new Error(err.detail || `Transcription failed: ${res.status}`)
      }

      const data = await res.json()
      if (data.text) {
        onTranscript(data.text)
      }
      setState('idle')
      setDurationMs(0)
    } catch (err: any) {
      setErrorMsg(err.message)
      setState('error')
      onError?.(err.message)
      setTimeout(() => setState('idle'), 3000)
    }
  }

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      cancel()
    }
  }, [])

  return {
    state,
    waveform,
    durationMs,
    errorMsg,
    start,
    stop,
    cancel,
  }
}

function getSupportedMimeType(): string {
  const types = [
    'audio/webm;codecs=opus',
    'audio/webm',
    'audio/ogg;codecs=opus',
    'audio/ogg',
    'audio/mp4',
  ]
  return types.find((t) => MediaRecorder.isTypeSupported(t)) ?? 'audio/webm'
}

function mimeTypeToExt(mime: string): string {
  if (mime.includes('ogg')) return '.ogg'
  if (mime.includes('mp4')) return '.mp4'
  return '.webm'
}
