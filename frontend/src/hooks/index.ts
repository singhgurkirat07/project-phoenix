import { useState, useEffect, useRef, useCallback } from 'react'

// ── useDebounce ───────────────────────────────────────────────────────

export function useDebounce<T>(value: T, delay: number): T {
  const [debounced, setDebounced] = useState(value)
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delay)
    return () => clearTimeout(timer)
  }, [value, delay])
  return debounced
}

// ── useLocalStorage ───────────────────────────────────────────────────

export function useLocalStorage<T>(key: string, initialValue: T): [T, (v: T) => void] {
  const [stored, setStored] = useState<T>(() => {
    try {
      const item = window.localStorage.getItem(key)
      return item ? JSON.parse(item) : initialValue
    } catch {
      return initialValue
    }
  })
  const setValue = (value: T) => {
    try {
      setStored(value)
      window.localStorage.setItem(key, JSON.stringify(value))
    } catch { /* ignore */ }
  }
  return [stored, setValue]
}

// ── useOnClickOutside ─────────────────────────────────────────────────

export function useOnClickOutside(
  ref: React.RefObject<HTMLElement>,
  handler: () => void,
) {
  useEffect(() => {
    const listener = (e: MouseEvent) => {
      if (!ref.current || ref.current.contains(e.target as Node)) return
      handler()
    }
    document.addEventListener('mousedown', listener)
    return () => document.removeEventListener('mousedown', listener)
  }, [ref, handler])
}

// ── useKeyboard ───────────────────────────────────────────────────────

export function useKeyboard(
  key: string,
  callback: () => void,
  modifier?: 'ctrl' | 'meta' | 'shift',
) {
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      const modOk = !modifier
        || (modifier === 'ctrl' && e.ctrlKey)
        || (modifier === 'meta' && e.metaKey)
        || (modifier === 'shift' && e.shiftKey)
      if (e.key === key && modOk) {
        e.preventDefault()
        callback()
      }
    }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [key, callback, modifier])
}

// ── useAutoSave ───────────────────────────────────────────────────────

export function useAutoSave(
  value: string,
  onSave: (v: string) => Promise<void>,
  delay = 1500,
) {
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const [saving, setSaving] = useState(false)
  const [lastSaved, setLastSaved] = useState<Date | null>(null)

  useEffect(() => {
    if (!value) return
    if (timerRef.current) clearTimeout(timerRef.current)
    timerRef.current = setTimeout(async () => {
      setSaving(true)
      try {
        await onSave(value)
        setLastSaved(new Date())
      } finally {
        setSaving(false)
      }
    }, delay)
    return () => { if (timerRef.current) clearTimeout(timerRef.current) }
  }, [value, delay])

  return { saving, lastSaved }
}
