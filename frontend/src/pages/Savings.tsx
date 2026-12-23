import { useState, type FormEvent, type ReactNode } from 'react'
import { Link, NavLink, useParams } from 'react-router'
import { BankTag } from '../components/BankTag'
import { ConfirmDialog, Dialog } from '../components/Dialog'
import { AmountInput, Field } from '../components/fields'
import { IconChevron, IconPencil, IconPlus, IconTrash } from '../components/icons'
import { PageHeader } from '../components/Layout'
import { EmptyState, ErrorState, FormError, LoadingBlock } from '../components/States'
import { api, ApiError } from '../lib/api'
import { BANK_NAMES } from '../lib/banks'
import { formatCRC, formatLongDate, formatShortDate, isZero, normalizeAmountInput, todayCR } from '../lib/format'
import type { Bank, Envelope, Goal } from '../lib/types'
import { useApi, useData } from '../state/data'

/** RF-40: la sección muestra BN y BAC; al elegir uno se abre su vista. */
export function SavingsPage() {
  const { bank } = useParams()
  const selected: Bank | null = bank === 'bn' ? 'BN' : bank === 'bac' ? 'BAC' : null

  return (
    <>
      <PageHeader
        title="Ahorros"
        description="Sobres del BN y objetivos del BAC. Mover dinero a tus ahorros es una transferencia interna: no cuenta como ingreso ni gasto."
      />
      <nav aria-label="Banco" className="mb-6 grid gap-3 sm:grid-cols-2">
        {(['BN', 'BAC'] as const).map((b) => (
          <NavLink
            key={b}
            to={`/ahorros/${b.toLowerCase()}`}
            className={({ isActive }) =>
              `flex items-center gap-4 rounded-[var(--radius-card)] border px-5 py-4 transition-colors ${
                isActive ? 'border-green bg-surface ring-1 ring-green' : 'border-line-soft bg-surface hover:border-line'
              }`
            }
          >
            <BankTag bank={b} />
            <span className="flex-1">
              <span className="block font-semibold">{b === 'BN' ? 'Sobres' : 'Objetivos'}</span>
              <span className="block text-sm text-ink-faint">{BANK_NAMES[b]}</span>
            </span>
            <IconChevron className="text-ink-faint" />
          </NavLink>
        ))}
      </nav>
      {selected === 'BN' && <SavingsBNView />}
      {selected === 'BAC' && <SavingsBACView />}
      {!selected && <p className="text-ink-soft">Elige un banco para ver sus ahorros.</p>}
    </>
  )
}

function TotalBubble({ label, amount, detail }: { label: string; amount: string; detail: string }) {
  return (
    <div className="inline-flex flex-wrap items-baseline gap-x-3 gap-y-1 rounded-full bg-green px-6 py-3.5 text-paper">
      <span className="text-sm font-medium opacity-80">{label}</span>
      <span className="amount text-2xl font-extrabold tracking-[-0.02em]">{formatCRC(amount)}</span>
      <span className="text-[0.8125rem] opacity-70">{detail}</span>
    </div>
  )
}

function MainAccountRow({ title, name, balance }: { title: string; name: string; balance: string }) {
  return (
    <div className="flex items-center justify-between gap-4 border-b border-line-soft pb-4">
      <div>
        <p className="text-sm text-ink-faint">{title}</p>
        <p className="font-semibold">{name}</p>
      </div>
      <p className="amount text-lg font-bold">{formatCRC(balance)}</p>
    </div>
  )
}

function NoBankAccount({ bank }: { bank: Bank }) {
  return (
    <EmptyState
      title={bank === 'BN' ? 'Primero crea la cuenta del BN' : 'Primero crea la Planilla del BAC'}
      message={
        bank === 'BN'
          ? 'Los sobres se alimentan desde la cuenta principal del BN.'
          : 'Los objetivos solo reciben dinero desde la Planilla del BAC.'
      }
      action={
        <Link to="/cuentas" className="btn btn-primary btn-sm">
          Ir a Cuentas
        </Link>
      }
    />
  )
}

// ---------------------------------------------------------------------------
// BN: sobres
// ---------------------------------------------------------------------------
type EnvelopeAction = { kind: 'create' } | { kind: 'rename' | 'deposit' | 'withdraw' | 'delete'; envelope: Envelope }

function SavingsBNView() {
  const bn = useApi(() => api.savingsBN(), [])
  const [action, setAction] = useState<EnvelopeAction | null>(null)
  const close = () => setAction(null)

  if (bn.error) return <ErrorState error={bn.error} onRetry={bn.reload} />
  if (!bn.data) return <LoadingBlock rows={3} />
  const { account, envelopes, total } = bn.data
  if (!account) return <NoBankAccount bank="BN" />

  return (
    <section aria-labelledby="ahorros-bn">
      <h2 id="ahorros-bn" className="sr-only">
        Ahorros del BN
      </h2>
      <TotalBubble label="Total del BN" amount={total} detail="cuenta principal más sobres" />

      <div className="panel mt-6 p-6">
        <MainAccountRow title="Cuenta principal" name={account.name} balance={account.balance} />
        <div className="mt-5 flex items-center justify-between gap-3">
          <h3 className="text-lg font-bold tracking-tight">Sobres</h3>
          <button type="button" className="btn btn-quiet btn-sm" onClick={() => setAction({ kind: 'create' })}>
            <IconPlus size={16} /> Crear sobre
          </button>
        </div>
        {envelopes.length === 0 ? (
          <div className="mt-4">
            <EmptyState
              title="Sin sobres todavía"
              message="Crea un sobre para apartar dinero de la cuenta principal, por ejemplo para gasolina o el marchamo."
            />
          </div>
        ) : (
          <ul className="mt-2 divide-y divide-line-soft">
            {envelopes.map((e) => (
              <li key={e.id} className="flex flex-wrap items-center gap-x-4 gap-y-3 py-4">
                <div className="min-w-0 flex-1">
                  <p className="truncate font-semibold">{e.name}</p>
                  <p className="amount text-xl font-bold tracking-[-0.02em]">{formatCRC(e.balance)}</p>
                </div>
                <div className="flex items-center gap-1.5">
                  <button type="button" className="btn btn-primary btn-sm" onClick={() => setAction({ kind: 'deposit', envelope: e })}>
                    Meter
                  </button>
                  <button
                    type="button"
                    className="btn btn-quiet btn-sm"
                    disabled={isZero(e.balance)}
                    onClick={() => setAction({ kind: 'withdraw', envelope: e })}
                  >
                    Sacar
                  </button>
                  <button
                    type="button"
                    className="icon-btn"
                    aria-label={`Renombrar ${e.name}`}
                    onClick={() => setAction({ kind: 'rename', envelope: e })}
                  >
                    <IconPencil size={17} />
                  </button>
                  <button
                    type="button"
                    className="icon-btn"
                    aria-label={`Eliminar ${e.name}`}
                    onClick={() => setAction({ kind: 'delete', envelope: e })}
                  >
                    <IconTrash size={17} />
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>

      <Dialog
        open={action?.kind === 'create' || action?.kind === 'rename'}
        onClose={close}
        title={action?.kind === 'rename' ? 'Renombrar sobre' : 'Crear sobre'}
        description={action?.kind === 'create' ? 'El sobre nace en ₡0.' : undefined}
      >
        {(action?.kind === 'create' || action?.kind === 'rename') && (
          <NameForm
            initial={action.kind === 'rename' ? action.envelope.name : ''}
            submitLabel={action.kind === 'rename' ? 'Guardar nombre' : 'Crear sobre'}
            onSubmit={async (name) => {
              if (action.kind === 'rename') await api.renameEnvelope(action.envelope.id, name)
              else await api.createEnvelope(name)
            }}
            successMessage={action.kind === 'rename' ? 'Sobre renombrado' : 'Sobre creado'}
            onDone={close}
          />
        )}
      </Dialog>

      <Dialog
        open={action?.kind === 'deposit' || action?.kind === 'withdraw'}
        onClose={close}
        title={action?.kind === 'withdraw' ? `Sacar del sobre ${action.envelope.name}` : `Meter al sobre ${action && 'envelope' in action ? action.envelope.name : ''}`}
        description={
          action?.kind === 'withdraw'
            ? `El dinero vuelve a la cuenta principal. Disponible en el sobre: ${formatCRC(action.envelope.balance)}.`
            : `Sale de la cuenta principal. Disponible: ${formatCRC(account.balance)}.`
        }
      >
        {(action?.kind === 'deposit' || action?.kind === 'withdraw') && (
          <TransferForm
            submitLabel={action.kind === 'withdraw' ? 'Sacar dinero' : 'Meter dinero'}
            successMessage={action.kind === 'withdraw' ? 'Dinero devuelto a la cuenta principal' : 'Dinero apartado en el sobre'}
            onSubmit={(amount, date) =>
              action.kind === 'withdraw'
                ? api.withdrawEnvelope(action.envelope.id, amount, date)
                : api.depositEnvelope(action.envelope.id, amount, date)
            }
            onDone={close}
          />
        )}
      </Dialog>

      <DeleteSavings
        open={action?.kind === 'delete'}
        title={`Eliminar el sobre ${action?.kind === 'delete' ? action.envelope.name : ''}`}
        message="Solo se puede eliminar un sobre con saldo ₡0. Su historial de transferencias se conserva."
        run={() => (action?.kind === 'delete' ? api.deleteEnvelope(action.envelope.id) : Promise.resolve())}
        successMessage="Sobre eliminado"
        onClose={close}
      />
    </section>
  )
}

// ---------------------------------------------------------------------------
// BAC: objetivos
// ---------------------------------------------------------------------------
type GoalAction = { kind: 'create' } | { kind: 'edit' | 'deposit' | 'withdraw-all' | 'delete'; goal: Goal }

function SavingsBACView() {
  const bac = useApi(() => api.savingsBAC(), [])
  const [action, setAction] = useState<GoalAction | null>(null)
  const close = () => setAction(null)

  if (bac.error) return <ErrorState error={bac.error} onRetry={bac.reload} />
  if (!bac.data) return <LoadingBlock rows={3} />
  const { account, goals, total } = bac.data
  if (!account) return <NoBankAccount bank="BAC" />

  return (
    <section aria-labelledby="ahorros-bac">
      <h2 id="ahorros-bac" className="sr-only">
        Ahorros del BAC
      </h2>
      <TotalBubble label="Total del BAC" amount={total} detail="Planilla más objetivos activos" />

      <div className="panel mt-6 p-6">
        <MainAccountRow title="Planilla" name={account.name} balance={account.balance} />
        <div className="mt-5 flex items-center justify-between gap-3">
          <h3 className="text-lg font-bold tracking-tight">Objetivos activos</h3>
          <button type="button" className="btn btn-quiet btn-sm" onClick={() => setAction({ kind: 'create' })}>
            <IconPlus size={16} /> Crear objetivo
          </button>
        </div>
        {goals.active.length === 0 ? (
          <div className="mt-4">
            <EmptyState
              title="Sin objetivos activos"
              message="Un objetivo retiene dinero de la Planilla hasta que lo retires completo."
            />
          </div>
        ) : (
          <ul className="mt-2 divide-y divide-line-soft">
            {goals.active.map((g) => (
              <li key={g.id} className="flex flex-wrap items-center gap-x-4 gap-y-3 py-4">
                <div className="min-w-0 flex-1">
                  <p className="truncate font-semibold">{g.name}</p>
                  <p className="amount text-xl font-bold tracking-[-0.02em]">{formatCRC(g.balance)}</p>
                  {g.target_date && (
                    <p className="text-[0.8125rem] text-ink-faint">Vence el {formatLongDate(g.target_date)}</p>
                  )}
                </div>
                <div className="flex items-center gap-1.5">
                  <button type="button" className="btn btn-primary btn-sm" onClick={() => setAction({ kind: 'deposit', goal: g })}>
                    Ingresar
                  </button>
                  <button
                    type="button"
                    className="btn btn-quiet btn-sm"
                    disabled={isZero(g.balance)}
                    onClick={() => setAction({ kind: 'withdraw-all', goal: g })}
                  >
                    Retirar todo
                  </button>
                  <button type="button" className="icon-btn" aria-label={`Editar ${g.name}`} onClick={() => setAction({ kind: 'edit', goal: g })}>
                    <IconPencil size={17} />
                  </button>
                  <button
                    type="button"
                    className="icon-btn"
                    aria-label={`Eliminar ${g.name}`}
                    onClick={() => setAction({ kind: 'delete', goal: g })}
                  >
                    <IconTrash size={17} />
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* RF-48: los objetivos cerrados van en una sección aparte y no se eliminan. */}
      {goals.closed.length > 0 && (
        <section aria-labelledby="objetivos-cerrados" className="mt-6">
          <h3 id="objetivos-cerrados" className="text-lg font-bold tracking-tight">
            Objetivos cerrados
          </h3>
          <p className="mt-1 text-sm text-ink-soft">Ya se retiraron por completo. Se conservan como historial.</p>
          <ul className="mt-3 grid gap-2">
            {goals.closed.map((g) => (
              <li key={g.id} className="flex items-center justify-between gap-4 rounded-[12px] border border-line-soft px-5 py-3.5">
                <span className="font-medium text-ink-soft">{g.name}</span>
                <span className="text-sm text-ink-faint">
                  Cerrado el {g.closed_at ? formatShortDate(g.closed_at.slice(0, 10)) : ''}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <Dialog
        open={action?.kind === 'create' || action?.kind === 'edit'}
        onClose={close}
        title={action?.kind === 'edit' ? 'Editar objetivo' : 'Crear objetivo'}
        description={action?.kind === 'create' ? 'El objetivo nace en ₡0.' : undefined}
      >
        {(action?.kind === 'create' || action?.kind === 'edit') && (
          <GoalForm goal={action.kind === 'edit' ? action.goal : undefined} onDone={close} />
        )}
      </Dialog>

      <Dialog
        open={action?.kind === 'deposit'}
        onClose={close}
        title={`Ingresar al objetivo ${action?.kind === 'deposit' ? action.goal.name : ''}`}
        description={`Sale de la Planilla. Disponible: ${formatCRC(account.balance)}.`}
      >
        {action?.kind === 'deposit' && (
          <TransferForm
            submitLabel="Ingresar dinero"
            successMessage="Dinero ingresado al objetivo"
            onSubmit={(amount, date) => api.depositGoal(action.goal.id, amount, date)}
            onDone={close}
          />
        )}
      </Dialog>

      <Dialog
        open={action?.kind === 'withdraw-all'}
        onClose={close}
        title={`Retirar todo de ${action?.kind === 'withdraw-all' ? action.goal.name : ''}`}
      >
        {action?.kind === 'withdraw-all' && <WithdrawAllForm goal={action.goal} onDone={close} />}
      </Dialog>

      <DeleteSavings
        open={action?.kind === 'delete'}
        title={`Eliminar el objetivo ${action?.kind === 'delete' ? action.goal.name : ''}`}
        message="Solo se puede eliminar un objetivo activo con saldo ₡0. Su historial se conserva."
        run={() => (action?.kind === 'delete' ? api.deleteGoal(action.goal.id) : Promise.resolve())}
        successMessage="Objetivo eliminado"
        onClose={close}
      />
    </section>
  )
}

// ---------------------------------------------------------------------------
// Formularios
// ---------------------------------------------------------------------------
function useSubmit() {
  const { invalidate, toast } = useData()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({})

  async function run(task: () => Promise<unknown>, success: string, onDone: () => void) {
    setBusy(true)
    setError(null)
    setFieldErrors({})
    try {
      await task()
      toast(success)
      invalidate()
      onDone()
    } catch (err) {
      if (err instanceof ApiError && err.details.length) {
        setFieldErrors(Object.fromEntries(err.details.map((d) => [d.field, d.message])))
      } else setError(err instanceof ApiError ? err.message : 'Ocurrió un error inesperado.')
    } finally {
      setBusy(false)
    }
  }
  return { busy, error, fieldErrors, setFieldErrors, run }
}

function SubmitRow({ busy, label, error }: { busy: boolean; label: string; error: string | null }) {
  return (
    <>
      <FormError message={error} />
      <button type="submit" className="btn btn-primary w-full" disabled={busy}>
        {busy ? 'Un momento…' : label}
      </button>
    </>
  )
}

function NameForm({
  initial,
  submitLabel,
  successMessage,
  onSubmit,
  onDone,
}: {
  initial: string
  submitLabel: string
  successMessage: string
  onSubmit: (name: string) => Promise<void>
  onDone: () => void
}) {
  const [name, setName] = useState(initial)
  const { busy, error, fieldErrors, setFieldErrors, run } = useSubmit()

  function submit(e: FormEvent) {
    e.preventDefault()
    if (!name.trim()) return setFieldErrors({ name: 'Escribe un nombre.' })
    void run(() => onSubmit(name.trim()), successMessage, onDone)
  }

  return (
    <form onSubmit={submit} noValidate className="grid gap-5">
      <Field label="Nombre" error={fieldErrors.name}>
        {({ id, describedBy, invalid }) => (
          <input
            id={id}
            className="input"
            maxLength={60}
            autoFocus
            placeholder="Ej. Gasolina"
            value={name}
            onChange={(e) => setName(e.target.value)}
            aria-describedby={describedBy}
            aria-invalid={invalid || undefined}
          />
        )}
      </Field>
      <SubmitRow busy={busy} label={submitLabel} error={error} />
    </form>
  )
}

function DateField({ value, onChange, error }: { value: string; onChange: (v: string) => void; error?: string }) {
  return (
    <Field label="Fecha" hint="Por defecto hoy. No puede ser futura." error={error}>
      {({ id, describedBy, invalid }) => (
        <input
          id={id}
          type="date"
          className="input"
          max={todayCR()}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          aria-describedby={describedBy}
          aria-invalid={invalid || undefined}
          required
        />
      )}
    </Field>
  )
}

function TransferForm({
  submitLabel,
  successMessage,
  onSubmit,
  onDone,
}: {
  submitLabel: string
  successMessage: string
  onSubmit: (amount: string, date: string) => Promise<unknown>
  onDone: () => void
}) {
  const [amount, setAmount] = useState('')
  const [date, setDate] = useState(todayCR())
  const { busy, error, fieldErrors, setFieldErrors, run } = useSubmit()

  function submit(e: FormEvent) {
    e.preventDefault()
    const normalized = normalizeAmountInput(amount)
    const errors: Record<string, string> = {}
    if (!normalized || /^0+\.00$/.test(normalized)) errors.amount = 'Escribe un monto mayor que cero, con hasta 2 decimales.'
    if (!date || date > todayCR()) errors.occurred_on = 'La fecha no puede ser futura.'
    if (Object.keys(errors).length || !normalized) return setFieldErrors(errors)
    void run(() => onSubmit(normalized, date), successMessage, onDone)
  }

  return (
    <form onSubmit={submit} noValidate className="grid gap-5">
      <Field label="Monto" error={fieldErrors.amount}>
        {({ id, describedBy, invalid }) => (
          <AmountInput id={id} value={amount} onChange={setAmount} describedBy={describedBy} invalid={invalid} autoFocus />
        )}
      </Field>
      <DateField value={date} onChange={setDate} error={fieldErrors.occurred_on} />
      <SubmitRow busy={busy} label={submitLabel} error={error} />
    </form>
  )
}

function GoalForm({ goal, onDone }: { goal?: Goal; onDone: () => void }) {
  const [name, setName] = useState(goal?.name ?? '')
  const [targetDate, setTargetDate] = useState(goal?.target_date ?? '')
  const { busy, error, fieldErrors, setFieldErrors, run } = useSubmit()

  function submit(e: FormEvent) {
    e.preventDefault()
    if (!name.trim()) return setFieldErrors({ name: 'Escribe un nombre.' })
    const date = targetDate || null
    void run(
      () => (goal ? api.updateGoal(goal.id, { name: name.trim(), target_date: date }) : api.createGoal(name.trim(), date)),
      goal ? 'Objetivo actualizado' : 'Objetivo creado',
      onDone,
    )
  }

  return (
    <form onSubmit={submit} noValidate className="grid gap-5">
      <Field label="Nombre" error={fieldErrors.name}>
        {({ id, describedBy, invalid }) => (
          <input
            id={id}
            className="input"
            maxLength={60}
            autoFocus
            placeholder="Ej. Marchamo"
            value={name}
            onChange={(e) => setName(e.target.value)}
            aria-describedby={describedBy}
            aria-invalid={invalid || undefined}
          />
        )}
      </Field>
      <Field label="Fecha de vencimiento" hint="Opcional y solo informativa." error={fieldErrors.target_date}>
        {({ id, describedBy, invalid }) => (
          <input
            id={id}
            type="date"
            className="input"
            value={targetDate}
            onChange={(e) => setTargetDate(e.target.value)}
            aria-describedby={describedBy}
            aria-invalid={invalid || undefined}
          />
        )}
      </Field>
      <SubmitRow busy={busy} label={goal ? 'Guardar cambios' : 'Crear objetivo'} error={error} />
    </form>
  )
}

function WithdrawAllForm({ goal, onDone }: { goal: Goal; onDone: () => void }) {
  const [date, setDate] = useState(todayCR())
  const { busy, error, fieldErrors, setFieldErrors, run } = useSubmit()

  function submit(e: FormEvent) {
    e.preventDefault()
    if (!date || date > todayCR()) return setFieldErrors({ occurred_on: 'La fecha no puede ser futura.' })
    void run(() => api.withdrawAllGoal(goal.id, date), 'Objetivo retirado y cerrado', onDone)
  }

  return (
    <form onSubmit={submit} noValidate className="grid gap-5">
      <div className="rounded-[12px] bg-gold-soft px-4 py-3.5 text-[0.9375rem] leading-relaxed text-[#5b4519]">
        Se pasarán <strong className="amount">{formatCRC(goal.balance)}</strong> a la Planilla y el objetivo quedará
        cerrado. El cierre es definitivo: no podrá recibir más dinero y este retiro no se podrá eliminar.
      </div>
      <DateField value={date} onChange={setDate} error={fieldErrors.occurred_on} />
      <SubmitRow busy={busy} label="Retirar todo y cerrar" error={error} />
    </form>
  )
}

function DeleteSavings({
  open,
  title,
  message,
  run: task,
  successMessage,
  onClose,
}: {
  open: boolean
  title: string
  message: ReactNode
  run: () => Promise<unknown>
  successMessage: string
  onClose: () => void
}) {
  const { busy, error, run } = useSubmit()
  return (
    <ConfirmDialog
      open={open}
      title={title}
      message={message}
      confirmLabel="Eliminar"
      danger
      busy={busy}
      error={error}
      onConfirm={() => void run(task, successMessage, onClose)}
      onClose={onClose}
    />
  )
}
