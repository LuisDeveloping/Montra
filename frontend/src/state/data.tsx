import { createContext, use, useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { ApiError } from '../lib/api'

/**
 * Versión de datos compartida: cada operación que cambia saldos la incrementa y
 * todas las pantallas vuelven a pedir al backend lo que muestran.
 */
interface DataState {
  version: number
  invalidate: () => void
  toast: (message: string) => void
  toastMessage: { id: number; text: string } | null
}

const DataContext = createContext<DataState | null>(null)

export function DataProvider({ children }: { children: ReactNode }) {
  const [version, setVersion] = useState(0)
  const [toastMessage, setToastMessage] = useState<{ id: number; text: string } | null>(null)
  const timer = useRef<number | undefined>(undefined)

  const invalidate = useCallback(() => setVersion((v) => v + 1), [])
  const toast = useCallback((text: string) => {
    window.clearTimeout(timer.current)
    setToastMessage({ id: Date.now(), text })
    timer.current = window.setTimeout(() => setToastMessage(null), 3200)
  }, [])

  const value = useMemo(() => ({ version, invalidate, toast, toastMessage }), [version, invalidate, toast, toastMessage])
  return <DataContext value={value}>{children}</DataContext>
}

export function useData(): DataState {
  const ctx = use(DataContext)
  if (!ctx) throw new Error('useData debe usarse dentro de DataProvider')
  return ctx
}

export interface AsyncState<T> {
  data: T | undefined
  error: ApiError | null
  loading: boolean
  reload: () => void
}

/** Pide datos al backend y los vuelve a pedir cuando cambian `deps` o la versión de datos. */
export function useApi<T>(fetcher: () => Promise<T>, deps: unknown[]): AsyncState<T> {
  const { version } = useData()
  const [data, setData] = useState<T | undefined>(undefined)
  const [error, setError] = useState<ApiError | null>(null)
  const [loading, setLoading] = useState(true)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let active = true
    setLoading(true)
    fetcher()
      .then((result) => {
        if (!active) return
        setData(result)
        setError(null)
      })
      .catch((err: unknown) => {
        if (!active) return
        setError(err instanceof ApiError ? err : new ApiError(0, 'unknown', 'Ocurrió un error inesperado.'))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [version, attempt, ...deps])

  const reload = useCallback(() => setAttempt((a) => a + 1), [])
  return { data, error, loading, reload }
}
