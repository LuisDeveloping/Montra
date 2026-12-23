import { useEffect, useState } from 'react'
import { Dialog } from '../components/Dialog'
import { HistoryList } from '../components/HistoryList'
import { IconPlus, IconSearch } from '../components/icons'
import { PageHeader } from '../components/Layout'
import { MovementForm } from '../components/MovementForm'
import { EmptyState, ErrorState, LoadingBlock } from '../components/States'
import { api } from '../lib/api'
import type { Bank, HistoryFilter } from '../lib/types'
import { useApi } from '../state/data'
import { BankFilter, TypeFilter } from './Summary'

const PAGE_SIZE = 50

export function MovementsPage() {
  const [type, setType] = useState<HistoryFilter>('all')
  const [bank, setBank] = useState<Bank | undefined>(undefined)
  const [search, setSearch] = useState('')
  const [q, setQ] = useState('')
  const [offset, setOffset] = useState(0)
  const [creating, setCreating] = useState(false)

  // Búsqueda con una pequeña espera para no consultar en cada tecla.
  useEffect(() => {
    const t = window.setTimeout(() => {
      setQ(search.trim())
      setOffset(0)
    }, 300)
    return () => window.clearTimeout(t)
  }, [search])

  const changeType = (v: HistoryFilter) => {
    setType(v)
    setOffset(0)
  }
  const changeBank = (v: Bank | undefined) => {
    setBank(v)
    setOffset(0)
  }

  const history = useApi(
    () => api.history({ type, bank, q: q || undefined, limit: PAGE_SIZE, offset }),
    [type, bank, q, offset],
  )
  const filtered = type !== 'all' || bank !== undefined || q !== ''
  const data = history.data

  return (
    <>
      <PageHeader
        title="Movimientos"
        description="Cada entrada, salida y transferencia interna de tus cuentas, de la más reciente a la más antigua."
        action={
          <button type="button" className="btn btn-primary" onClick={() => setCreating(true)}>
            <IconPlus size={17} /> Nuevo movimiento
          </button>
        }
      />

      <div className="relative max-w-md">
        <IconSearch className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-ink-faint" />
        <label htmlFor="buscar" className="sr-only">
          Buscar por descripción o categoría
        </label>
        <input
          id="buscar"
          type="search"
          className="input pl-10"
          placeholder="Buscar por descripción o categoría"
          value={search}
          maxLength={120}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      <section aria-labelledby="historial" className="panel mt-6 p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 id="historial" className="text-lg font-bold tracking-tight">
            Historial
            {data && <span className="ml-2 text-sm font-medium text-ink-faint">{data.total}</span>}
          </h2>
          <TypeFilter value={type} onChange={changeType} />
        </div>
        <BankFilter value={bank} onChange={changeBank} className="mt-4" />
        {q && type === 'all' && (
          <p className="mt-3 text-[0.8125rem] text-ink-faint">La búsqueda no incluye transferencias internas.</p>
        )}

        <div className="mt-2">
          {history.error ? (
            <ErrorState error={history.error} onRetry={history.reload} />
          ) : !data ? (
            <LoadingBlock rows={5} />
          ) : data.items.length === 0 ? (
            <div className="pt-4">
              {filtered ? (
                <EmptyState title="Nada coincide con estos filtros" message="Prueba con otra búsqueda o quita los filtros." />
              ) : (
                <EmptyState
                  title="Todavía no hay movimientos"
                  message="Registra tu primer ingreso o gasto y aparecerá aquí."
                  action={
                    <button type="button" className="btn btn-primary btn-sm" onClick={() => setCreating(true)}>
                      <IconPlus size={16} /> Nuevo movimiento
                    </button>
                  }
                />
              )}
            </div>
          ) : (
            <>
              <HistoryList items={data.items} actions />
              {data.total > PAGE_SIZE && (
                <nav aria-label="Páginas" className="mt-4 flex items-center justify-between border-t border-line-soft pt-4">
                  <p className="text-sm text-ink-faint">
                    {offset + 1} a {Math.min(offset + PAGE_SIZE, data.total)} de {data.total}
                  </p>
                  <div className="flex gap-2">
                    <button
                      type="button"
                      className="btn btn-quiet btn-sm"
                      disabled={offset === 0 || history.loading}
                      onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
                    >
                      Anteriores
                    </button>
                    <button
                      type="button"
                      className="btn btn-quiet btn-sm"
                      disabled={offset + PAGE_SIZE >= data.total || history.loading}
                      onClick={() => setOffset(offset + PAGE_SIZE)}
                    >
                      Siguientes
                    </button>
                  </div>
                </nav>
              )}
            </>
          )}
        </div>
      </section>

      <Dialog open={creating} onClose={() => setCreating(false)} title="Nuevo movimiento">
        {creating && <MovementForm onDone={() => setCreating(false)} />}
      </Dialog>
    </>
  )
}
