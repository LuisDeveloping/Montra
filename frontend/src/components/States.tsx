import type { ReactNode } from 'react'
import type { ApiError } from '../lib/api'

/** RF-05: tres estados estándar en cada pantalla. */

export function LoadingBlock({ rows = 3, label = 'Cargando…' }: { rows?: number; label?: string }) {
  return (
    <div role="status" aria-live="polite" className="grid gap-3 py-2">
      <span className="sr-only">{label}</span>
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="flex items-center gap-3">
          <div className="skeleton size-10 shrink-0 rounded-full" />
          <div className="grid flex-1 gap-2">
            <div className="skeleton h-3.5 w-2/5" />
            <div className="skeleton h-3 w-3/5" />
          </div>
          <div className="skeleton h-4 w-20" />
        </div>
      ))}
    </div>
  )
}

export function EmptyState({ title, message, action }: { title: string; message?: ReactNode; action?: ReactNode }) {
  return (
    <div className="grid justify-items-start gap-2 rounded-[12px] border border-dashed border-line px-5 py-7">
      <p className="font-semibold">{title}</p>
      {message && <p className="max-w-prose text-sm text-ink-soft">{message}</p>}
      {action && <div className="mt-2">{action}</div>}
    </div>
  )
}

export function ErrorState({ error, onRetry }: { error: ApiError; onRetry: () => void }) {
  return (
    <div role="alert" className="grid justify-items-start gap-2 rounded-[12px] bg-carmine-soft px-5 py-5">
      <p className="font-semibold text-carmine">No se pudo cargar esta información.</p>
      <p className="text-sm text-ink-soft">{error.message}</p>
      <button type="button" className="btn btn-quiet btn-sm mt-1 bg-surface" onClick={onRetry}>
        Reintentar
      </button>
    </div>
  )
}

export function FormError({ message }: { message: string | null }) {
  if (!message) return null
  return (
    <p role="alert" className="rounded-[10px] bg-carmine-soft px-3.5 py-2.5 text-sm text-carmine">
      {message}
    </p>
  )
}
