import { useState } from 'react'
import { Link } from 'react-router'
import { BankTag } from '../components/BankTag'
import { AccountTransferForm } from '../components/AccountTransferForm'
import { Dialog } from '../components/Dialog'
import { Guilloche } from '../components/Guilloche'
import { HistoryList } from '../components/HistoryList'
import { IconPlus, IconTransfer } from '../components/icons'
import { MovementForm } from '../components/MovementForm'
import { EmptyState, ErrorState, LoadingBlock } from '../components/States'
import { api } from '../lib/api'
import { formatCRC, monthName, plural } from '../lib/format'
import type { Account, Bank, HistoryFilter } from '../lib/types'
import { useApi } from '../state/data'

export function SummaryPage() {
  const summary = useApi(() => api.summary(), [])
  const accounts = useApi(() => api.accounts(), [])
  const [dialog, setDialog] = useState<{ accountId?: string } | null>(null)
  const [transferring, setTransferring] = useState(false)

  const month = summary.data ? monthName(summary.data.month.month) : ''

  return (
    <>
      <h1 className="sr-only">Resumen</h1>

      {/* Saldo total (RF-10, RN-06) */}
      <section
        aria-labelledby="saldo-total"
        className="relative overflow-hidden rounded-[var(--radius-hero)] bg-surface px-6 py-8 ring-1 ring-line-soft sm:px-10 sm:py-11"
      >
        <Guilloche className="pointer-events-none absolute -right-28 top-1/2 size-[30rem] -translate-y-1/2 sm:-right-16" />
        <div className="relative max-w-xl">
          <p id="saldo-total" className="font-medium text-ink-soft">
            Saldo total
          </p>
          {summary.error ? (
            <div className="mt-4">
              <ErrorState error={summary.error} onRetry={summary.reload} />
            </div>
          ) : !summary.data ? (
            <div className="skeleton mt-3 h-16 w-72" role="status" aria-label="Cargando saldo total" />
          ) : (
            <>
              <p className="amount mt-1 text-[3.25rem] font-extrabold leading-none tracking-[-0.045em] sm:text-[4.5rem]">
                {formatCRC(summary.data.total_balance)}
              </p>
              <p className="mt-4 text-[0.9375rem] text-ink-soft">
                {plural(summary.data.accounts_count, 'cuenta registrada', 'cuentas registradas')}. Incluye los sobres del
                BN; no incluye el dinero en objetivos del BAC.
              </p>
            </>
          )}
          <div className="mt-7 flex flex-wrap gap-3">
            <button type="button" className="btn btn-primary" onClick={() => setDialog({})}>
              <IconPlus size={17} /> Registrar movimiento
            </button>
            {accounts.data && accounts.data.length >= 2 && (
              <button type="button" className="btn btn-quiet" onClick={() => setTransferring(true)}>
                <IconTransfer size={17} /> Transferir entre cuentas
              </button>
            )}
          </div>
        </div>
      </section>

      {/* Tarjetas por cuenta (RF-11, RN-14) */}
      <section aria-label="Cuentas" className="mt-6">
        {accounts.error ? (
          <ErrorState error={accounts.error} onRetry={accounts.reload} />
        ) : !accounts.data ? (
          <div className="grid gap-4 md:grid-cols-2">
            <div className="skeleton h-44" />
            <div className="skeleton h-44" />
          </div>
        ) : accounts.data.length === 0 ? (
          <EmptyState
            title="Aún no tienes cuentas"
            message="Crea la cuenta del BN o la Planilla del BAC para empezar a registrar movimientos. Todo arranca en ₡0."
            action={
              <Link to="/cuentas" className="btn btn-primary btn-sm">
                Crear una cuenta
              </Link>
            }
          />
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {accounts.data.map((a) => (
              <AccountCard key={a.id} account={a} month={month} onAdd={() => setDialog({ accountId: a.id })} />
            ))}
          </div>
        )}
      </section>

      {/* Métricas del mes (RF-12, RN-13) */}
      {summary.data && (
        <section aria-label={`Métricas de ${month}`} className="panel mt-6 grid divide-line-soft sm:grid-cols-3 sm:divide-x">
          <Metric label={`Ingresos de ${month}`} value={formatCRC(summary.data.month.income)} tone="text-green" />
          <Metric label={`Gastos de ${month}`} value={formatCRC(summary.data.month.expense)} tone="text-carmine" />
          <Metric
            label="Disponible para ahorrar"
            value={formatCRC(summary.data.month.available_to_save)}
            tone={summary.data.month.available_to_save.startsWith('-') ? 'text-carmine' : 'text-ink'}
            hint="Ingresos menos gastos del mes"
          />
        </section>
      )}

      <div className="mt-6 grid items-start gap-6 lg:grid-cols-[1fr_22rem]">
        <RecentMovements />
        <section aria-labelledby="registro-rapido" className="panel hidden p-6 lg:block">
          <h2 id="registro-rapido" className="mb-5 text-lg font-bold tracking-tight">
            Registrar movimiento
          </h2>
          <MovementForm compact />
        </section>
      </div>

      <Dialog
        open={dialog !== null}
        onClose={() => setDialog(null)}
        title="Registrar movimiento"
        description="Ingresos y gastos se registran en una cuenta principal."
      >
        {dialog && <MovementForm defaultAccountId={dialog.accountId} onDone={() => setDialog(null)} />}
      </Dialog>

      <Dialog
        open={transferring}
        onClose={() => setTransferring(false)}
        title="Transferir entre cuentas"
        description="Mueve dinero entre la cuenta del BN y la Planilla del BAC."
      >
        {transferring && <AccountTransferForm onDone={() => setTransferring(false)} />}
      </Dialog>
    </>
  )
}

function AccountCard({ account, month, onAdd }: { account: Account; month: string; onAdd: () => void }) {
  return (
    <article className="panel flex flex-col p-6">
      <div className="flex items-start justify-between gap-3">
        <div>
          <BankTag bank={account.bank} />
          <h2 className="mt-2 font-semibold">{account.name}</h2>
        </div>
        <button
          type="button"
          onClick={onAdd}
          className="icon-btn border border-line"
          aria-label={`Registrar movimiento en ${account.name}`}
        >
          <IconPlus size={17} />
        </button>
      </div>
      <p className="amount mt-4 text-[2.125rem] font-extrabold leading-none tracking-[-0.035em]">
        {formatCRC(account.balance)}
      </p>
      <dl className="mt-5 flex gap-8 border-t border-line-soft pt-4 text-sm">
        <div>
          <dt className="text-ink-faint">Entradas de {month}</dt>
          <dd className="amount mt-0.5 font-semibold text-green">{formatCRC(account.month_income, { sign: '+' })}</dd>
        </div>
        <div>
          <dt className="text-ink-faint">Salidas de {month}</dt>
          <dd className="amount mt-0.5 font-semibold text-carmine">{formatCRC(account.month_expense, { sign: '-' })}</dd>
        </div>
      </dl>
    </article>
  )
}

function Metric({ label, value, tone, hint }: { label: string; value: string; tone: string; hint?: string }) {
  return (
    <div className="border-b border-line-soft px-6 py-5 last:border-b-0 sm:border-b-0">
      <p className="text-sm text-ink-soft">{label}</p>
      <p className={`amount mt-1 text-2xl font-bold tracking-[-0.02em] ${tone}`}>{value}</p>
      {hint && <p className="mt-0.5 text-[0.8125rem] text-ink-faint">{hint}</p>}
    </div>
  )
}

function RecentMovements() {
  const [type, setType] = useState<HistoryFilter>('all')
  const [bank, setBank] = useState<Bank | undefined>(undefined)
  const history = useApi(() => api.history({ type, bank, limit: 10 }), [type, bank])

  return (
    <section aria-labelledby="recientes" className="panel p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id="recientes" className="text-lg font-bold tracking-tight">
          Movimientos recientes
        </h2>
        <TypeFilter value={type} onChange={setType} />
      </div>
      <BankFilter value={bank} onChange={setBank} className="mt-4" />
      <div className="mt-2">
        {history.error ? (
          <ErrorState error={history.error} onRetry={history.reload} />
        ) : !history.data ? (
          <LoadingBlock />
        ) : history.data.items.length === 0 ? (
          <p className="py-6 text-sm text-ink-soft">
            {type === 'all' && !bank ? 'Todavía no hay movimientos. Registra el primero.' : 'No hay movimientos con estos filtros.'}
          </p>
        ) : (
          <>
            <HistoryList items={history.data.items} />
            {history.data.total > history.data.items.length && (
              <Link to="/movimientos" className="mt-2 inline-block text-sm font-semibold text-green hover:underline">
                Ver los {history.data.total} movimientos
              </Link>
            )}
          </>
        )}
      </div>
    </section>
  )
}

export function TypeFilter({ value, onChange }: { value: HistoryFilter; onChange: (v: HistoryFilter) => void }) {
  const options: [HistoryFilter, string][] = [
    ['all', 'Todos'],
    ['income', 'Entradas'],
    ['expense', 'Salidas'],
  ]
  return (
    <div className="segmented" role="group" aria-label="Filtrar por tipo">
      {options.map(([v, label]) => (
        <button key={v} type="button" aria-pressed={value === v} onClick={() => onChange(v)}>
          {label}
        </button>
      ))}
    </div>
  )
}

export function BankFilter({
  value,
  onChange,
  className = '',
}: {
  value: Bank | undefined
  onChange: (v: Bank | undefined) => void
  className?: string
}) {
  const options: [Bank | undefined, string][] = [
    [undefined, 'Todos los bancos'],
    ['BN', 'BN'],
    ['BAC', 'BAC'],
  ]
  return (
    <div className={`flex flex-wrap gap-2 ${className}`} role="group" aria-label="Filtrar por banco">
      {options.map(([v, label]) => (
        <button key={label} type="button" className="chip" aria-pressed={value === v} onClick={() => onChange(v)}>
          {label}
        </button>
      ))}
    </div>
  )
}
