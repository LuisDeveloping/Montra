import { useState, type FormEvent } from 'react'
import { AccountTransferForm } from '../components/AccountTransferForm'
import { BankTag } from '../components/BankTag'
import { ConfirmDialog, Dialog } from '../components/Dialog'
import { AmountInput, Field } from '../components/fields'
import { IconLock, IconPencil, IconPlus, IconTransfer, IconTrash } from '../components/icons'
import { PageHeader } from '../components/Layout'
import { EmptyState, ErrorState, FormError } from '../components/States'
import { api, ApiError } from '../lib/api'
import { BANK_ACCOUNT_HINT, BANK_NAMES } from '../lib/banks'
import { formatCRC, normalizeAmountInput } from '../lib/format'
import type { Account, Bank } from '../lib/types'
import { useApi, useData } from '../state/data'

export function AccountsPage() {
  const accounts = useApi(() => api.accounts(), [])
  const summary = useApi(() => api.summary(), [])
  const [creating, setCreating] = useState(false)
  const [editing, setEditing] = useState<Account | null>(null)
  const [deleting, setDeleting] = useState<Account | null>(null)
  const [transferring, setTransferring] = useState(false)

  const existing = new Set(accounts.data?.map((a) => a.bank))

  return (
    <>
      <PageHeader
        title="Cuentas"
        description="El saldo de cada cuenta se calcula con su saldo inicial y los movimientos que registres."
        action={
          <div className="flex flex-wrap gap-3">
            {existing.has('BN') && existing.has('BAC') && (
              <button type="button" className="btn btn-quiet" onClick={() => setTransferring(true)}>
                <IconTransfer size={17} /> Transferir entre cuentas
              </button>
            )}
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => setCreating(true)}
              disabled={existing.has('BN') && existing.has('BAC')}
            >
              <IconPlus size={17} /> Agregar cuenta
            </button>
          </div>
        }
      />

      {summary.data && accounts.data && accounts.data.length > 0 && (
        <div className="panel mb-6 inline-grid gap-0.5 px-5 py-4">
          <p className="text-sm text-ink-soft">Total en CRC</p>
          <p className="amount text-2xl font-extrabold tracking-[-0.02em]">{formatCRC(summary.data.total_balance)}</p>
          <p className="text-[0.8125rem] text-ink-faint">Incluye los sobres del BN, sin objetivos del BAC</p>
        </div>
      )}

      {accounts.error ? (
        <ErrorState error={accounts.error} onRetry={accounts.reload} />
      ) : !accounts.data ? (
        <div className="grid gap-4 md:grid-cols-2">
          <div className="skeleton h-48" />
          <div className="skeleton h-48" />
        </div>
      ) : accounts.data.length === 0 ? (
        <EmptyState
          title="Crea tu primera cuenta"
          message="Montra trabaja con una cuenta por banco: la cuenta del BN y la Planilla del BAC. Empiezan en ₡0, salvo que indiques un saldo inicial."
          action={
            <button type="button" className="btn btn-primary btn-sm" onClick={() => setCreating(true)}>
              <IconPlus size={16} /> Agregar cuenta
            </button>
          }
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {accounts.data.map((a) => (
            <article key={a.id} className="panel p-6">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <BankTag bank={a.bank} />
                  <h2 className="mt-2 text-lg font-bold tracking-tight">{a.name}</h2>
                  <p className="text-sm text-ink-faint">{BANK_NAMES[a.bank]}, colones</p>
                </div>
                <div className="flex">
                  <button type="button" className="icon-btn" onClick={() => setEditing(a)} aria-label={`Editar ${a.name}`}>
                    <IconPencil size={17} />
                  </button>
                  <button type="button" className="icon-btn" onClick={() => setDeleting(a)} aria-label={`Eliminar ${a.name}`}>
                    <IconTrash size={17} />
                  </button>
                </div>
              </div>
              <p className="amount mt-5 text-[2rem] font-extrabold leading-none tracking-[-0.035em]">{formatCRC(a.balance)}</p>
              <p className="mt-2 text-sm text-ink-faint">Saldo inicial {formatCRC(a.initial_balance)}</p>
            </article>
          ))}
        </div>
      )}

      <Dialog open={creating} onClose={() => setCreating(false)} title="Agregar cuenta">
        {creating && <CreateAccountForm existing={existing} onDone={() => setCreating(false)} />}
      </Dialog>
      <Dialog open={editing !== null} onClose={() => setEditing(null)} title="Editar cuenta">
        {editing && <EditAccountForm account={editing} onDone={() => setEditing(null)} />}
      </Dialog>
      <Dialog
        open={transferring}
        onClose={() => setTransferring(false)}
        title="Transferir entre cuentas"
        description="Mueve dinero entre la cuenta del BN y la Planilla del BAC."
      >
        {transferring && <AccountTransferForm onDone={() => setTransferring(false)} />}
      </Dialog>
      <DeleteAccount account={deleting} onClose={() => setDeleting(null)} />
    </>
  )
}

function CreateAccountForm({ existing, onDone }: { existing: Set<Bank>; onDone: () => void }) {
  const { invalidate, toast } = useData()
  const firstFree: Bank | null = !existing.has('BN') ? 'BN' : !existing.has('BAC') ? 'BAC' : null
  const [bank, setBank] = useState<Bank | null>(firstFree)
  const [name, setName] = useState('')
  const [initial, setInitial] = useState('0')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function submit(e: FormEvent) {
    e.preventDefault()
    const next: Record<string, string> = {}
    const normalized = normalizeAmountInput(initial || '0')
    if (!bank) next.bank = 'Elige un banco.'
    if (!name.trim()) next.name = 'Escribe un nombre para la cuenta.'
    if (normalized === null) next.initial_balance = 'Escribe un monto válido, con hasta 2 decimales.'
    setErrors(next)
    setFormError(null)
    if (Object.keys(next).length > 0 || !bank || normalized === null) return
    setBusy(true)
    try {
      await api.createAccount({ bank, name: name.trim(), initial_balance: normalized })
      toast('Cuenta creada')
      invalidate()
      onDone()
    } catch (err) {
      if (err instanceof ApiError && err.details.length) {
        setErrors(Object.fromEntries(err.details.map((d) => [d.field, d.message])))
      } else setFormError(err instanceof ApiError ? err.message : 'Ocurrió un error inesperado.')
    } finally {
      setBusy(false)
    }
  }

  const choices: (Bank | 'BCR')[] = ['BN', 'BAC', 'BCR']

  return (
    <form onSubmit={submit} noValidate className="grid gap-5">
      <fieldset>
        <legend className="field-label mb-2">Banco</legend>
        <div className="grid gap-2">
          {choices.map((b) => {
            const soon = b === 'BCR'
            const taken = !soon && existing.has(b)
            const disabled = soon || taken
            const selected = bank === b
            return (
              <label
                key={b}
                className={`flex items-center gap-3 rounded-[12px] border px-4 py-3 transition-colors ${
                  selected ? 'border-green bg-green-soft/50' : 'border-line'
                } ${disabled ? 'cursor-not-allowed opacity-60' : 'cursor-pointer hover:border-ink-faint'}`}
              >
                <input
                  type="radio"
                  name="bank"
                  value={b}
                  className="sr-only"
                  checked={selected}
                  disabled={disabled}
                  onChange={() => !soon && setBank(b)}
                />
                <BankTag bank={b} />
                <span className="flex-1">
                  <span className="block font-semibold">{BANK_NAMES[b]}</span>
                  <span className="block text-[0.8125rem] text-ink-faint">
                    {soon ? 'Todavía no disponible' : taken ? 'Ya tienes esta cuenta' : BANK_ACCOUNT_HINT[b]}
                  </span>
                </span>
                {soon && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-paper-deep px-2.5 py-1 text-xs font-semibold text-ink-soft">
                    <IconLock size={12} /> Próximamente
                  </span>
                )}
                {selected && <span className="size-2.5 rounded-full bg-green" aria-hidden="true" />}
              </label>
            )
          })}
        </div>
        {errors.bank && <p className="field-error mt-2">{errors.bank}</p>}
      </fieldset>

      <Field label="Nombre" error={errors.name}>
        {({ id, describedBy, invalid }) => (
          <input
            id={id}
            className="input"
            maxLength={60}
            placeholder={bank === 'BAC' ? 'Ej. Cuenta de planilla' : 'Ej. Cuenta de ahorro'}
            value={name}
            onChange={(e) => setName(e.target.value)}
            aria-describedby={describedBy}
            aria-invalid={invalid || undefined}
          />
        )}
      </Field>

      <Field label="Saldo inicial" hint="Déjalo en ₡0 para empezar desde cero." error={errors.initial_balance}>
        {({ id, describedBy, invalid }) => (
          <AmountInput id={id} value={initial} onChange={setInitial} describedBy={describedBy} invalid={invalid} />
        )}
      </Field>

      <FormError message={formError} />
      <button type="submit" className="btn btn-primary w-full" disabled={busy || !firstFree}>
        {busy ? 'Creando…' : 'Crear cuenta'}
      </button>
    </form>
  )
}

function EditAccountForm({ account, onDone }: { account: Account; onDone: () => void }) {
  const { invalidate, toast } = useData()
  const [name, setName] = useState(account.name)
  const [initial, setInitial] = useState(account.initial_balance.replace(/\.00$/, ''))
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function submit(e: FormEvent) {
    e.preventDefault()
    const next: Record<string, string> = {}
    const normalized = normalizeAmountInput(initial || '0')
    if (!name.trim()) next.name = 'Escribe un nombre para la cuenta.'
    if (normalized === null) next.initial_balance = 'Escribe un monto válido, con hasta 2 decimales.'
    setErrors(next)
    setFormError(null)
    if (Object.keys(next).length > 0 || normalized === null) return
    setBusy(true)
    try {
      await api.updateAccount(account.id, { name: name.trim(), initial_balance: normalized })
      toast('Cuenta actualizada')
      invalidate()
      onDone()
    } catch (err) {
      if (err instanceof ApiError && err.details.length) {
        setErrors(Object.fromEntries(err.details.map((d) => [d.field, d.message])))
      } else setFormError(err instanceof ApiError ? err.message : 'Ocurrió un error inesperado.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} noValidate className="grid gap-5">
      <p className="flex items-center gap-2 text-sm text-ink-soft">
        <BankTag bank={account.bank} /> {BANK_NAMES[account.bank]}
      </p>
      <Field label="Nombre" error={errors.name}>
        {({ id, describedBy, invalid }) => (
          <input
            id={id}
            className="input"
            maxLength={60}
            value={name}
            onChange={(e) => setName(e.target.value)}
            aria-describedby={describedBy}
            aria-invalid={invalid || undefined}
          />
        )}
      </Field>
      <Field
        label="Saldo inicial"
        hint="Puedes cambiarlo siempre que ningún saldo quede en negativo."
        error={errors.initial_balance}
      >
        {({ id, describedBy, invalid }) => (
          <AmountInput id={id} value={initial} onChange={setInitial} describedBy={describedBy} invalid={invalid} />
        )}
      </Field>
      <FormError message={formError} />
      <button type="submit" className="btn btn-primary w-full" disabled={busy}>
        {busy ? 'Guardando…' : 'Guardar cambios'}
      </button>
    </form>
  )
}

function DeleteAccount({ account, onClose }: { account: Account | null; onClose: () => void }) {
  const { invalidate, toast } = useData()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function confirm() {
    if (!account) return
    setBusy(true)
    setError(null)
    try {
      await api.deleteAccount(account.id)
      toast('Cuenta eliminada')
      invalidate()
      onClose()
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Ocurrió un error inesperado.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <ConfirmDialog
      open={account !== null}
      title={`Eliminar ${account?.name ?? 'cuenta'}`}
      message="Solo se puede eliminar una cuenta sin movimientos, transferencias entre cuentas, sobres ni objetivos."
      confirmLabel="Eliminar cuenta"
      danger
      busy={busy}
      error={error}
      onConfirm={confirm}
      onClose={() => {
        setError(null)
        onClose()
      }}
    />
  )
}
