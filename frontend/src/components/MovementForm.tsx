import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { api, ApiError } from '../lib/api'
import { normalizeAmountInput, todayCR } from '../lib/format'
import type { HistoryItem, MovementKind } from '../lib/types'
import { useApi, useData } from '../state/data'
import { AmountInput, Field } from './fields'
import { IconIn, IconOut } from './icons'
import { FormError, LoadingBlock } from './States'

interface MovementFormProps {
  /** Cuenta preseleccionada (botón + de la tarjeta, RF-11). */
  defaultAccountId?: string
  /** Movimiento a editar (RF-24, RF-26). */
  editing?: HistoryItem
  onDone?: () => void
  compact?: boolean
}

type Errors = Partial<Record<'amount' | 'account_id' | 'category_id' | 'description' | 'occurred_on', string>>

export function MovementForm({ defaultAccountId, editing, onDone, compact }: MovementFormProps) {
  const { invalidate, toast } = useData()
  const accounts = useApi(() => api.accounts(), [])
  const categories = useApi(() => api.categories(), [])

  const [kind, setKind] = useState<MovementKind>(editing?.type === 'income' ? 'income' : 'expense')
  const [amount, setAmount] = useState(editing ? editing.amount.replace(/\.00$/, '') : '')
  const [accountId, setAccountId] = useState(editing?.account.id ?? defaultAccountId ?? '')
  const [categoryId, setCategoryId] = useState<string>(editing?.category ? String(editing.category.id) : '')
  const [description, setDescription] = useState(editing?.description ?? '')
  const [date, setDate] = useState(editing?.occurred_on ?? todayCR())
  const [errors, setErrors] = useState<Errors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  if (accounts.loading && !accounts.data) return <LoadingBlock rows={2} />
  if (accounts.data && accounts.data.length === 0) {
    return (
      <p className="text-sm text-ink-soft">
        Para registrar movimientos primero necesitas una cuenta.{' '}
        <Link to="/cuentas" className="font-semibold text-green underline underline-offset-2">
          Crear una cuenta
        </Link>
      </p>
    )
  }

  const selectedAccount = accountId || accounts.data?.[0]?.id || ''
  const options = (categories.data ?? []).filter((c) => c.kind === kind)

  function switchKind(next: MovementKind) {
    if (next === kind) return
    setKind(next)
    setCategoryId('')
  }

  async function submit(e: FormEvent) {
    e.preventDefault()
    const next: Errors = {}
    const normalized = normalizeAmountInput(amount)
    if (!normalized || /^0+\.00$/.test(normalized)) next.amount = 'Escribe un monto mayor que cero, con hasta 2 decimales.'
    if (!selectedAccount) next.account_id = 'Elige una cuenta.'
    if (!categoryId) next.category_id = 'Elige una categoría.'
    if (date > todayCR()) next.occurred_on = 'La fecha no puede ser futura.'
    setErrors(next)
    setFormError(null)
    if (Object.keys(next).length > 0 || !normalized) return

    const payload = {
      account_id: selectedAccount,
      kind,
      amount: normalized,
      category_id: Number(categoryId),
      description: description.trim() || null,
      occurred_on: date,
    }
    setBusy(true)
    try {
      if (editing) {
        await api.updateMovement(editing.id, payload)
        toast('Movimiento actualizado')
      } else {
        await api.createMovement(payload)
        toast(kind === 'income' ? 'Ingreso registrado' : 'Gasto registrado')
        setAmount('')
        setDescription('')
      }
      invalidate()
      onDone?.()
    } catch (err) {
      if (err instanceof ApiError && err.details.length > 0) {
        const fieldErrors: Errors = {}
        for (const d of err.details) fieldErrors[d.field as keyof Errors] = d.message
        setErrors(fieldErrors)
      } else {
        setFormError(err instanceof ApiError ? err.message : 'Ocurrió un error inesperado.')
      }
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} noValidate className={compact ? 'grid gap-4' : 'grid gap-5'}>
      <div className="segmented w-full" role="group" aria-label="Tipo de movimiento">
        <button
          type="button"
          aria-pressed={kind === 'income'}
          onClick={() => switchKind('income')}
          className="flex flex-1 items-center justify-center gap-1.5"
        >
          <IconIn size={15} className={kind === 'income' ? 'text-green' : ''} /> Ingreso
        </button>
        <button
          type="button"
          aria-pressed={kind === 'expense'}
          onClick={() => switchKind('expense')}
          className="flex flex-1 items-center justify-center gap-1.5"
        >
          <IconOut size={15} className={kind === 'expense' ? 'text-carmine' : ''} /> Gasto
        </button>
      </div>

      <Field label="Monto" error={errors.amount}>
        {({ id, describedBy, invalid }) => (
          <AmountInput id={id} value={amount} onChange={setAmount} describedBy={describedBy} invalid={invalid} />
        )}
      </Field>

      <Field label="Cuenta" error={errors.account_id}>
        {({ id, describedBy, invalid }) => (
          <select
            id={id}
            className="input"
            value={selectedAccount}
            onChange={(e) => setAccountId(e.target.value)}
            aria-describedby={describedBy}
            aria-invalid={invalid || undefined}
          >
            {(accounts.data ?? []).map((a) => (
              <option key={a.id} value={a.id}>
                {a.bank} · {a.name}
              </option>
            ))}
          </select>
        )}
      </Field>

      <Field label="Categoría" error={errors.category_id}>
        {({ id, describedBy, invalid }) => (
          <select
            id={id}
            className="input"
            value={categoryId}
            onChange={(e) => setCategoryId(e.target.value)}
            aria-describedby={describedBy}
            aria-invalid={invalid || undefined}
          >
            <option value="" disabled>
              {categories.loading ? 'Cargando categorías…' : 'Elige una categoría'}
            </option>
            {options.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        )}
      </Field>

      <Field
        label="Descripción"
        hint={description.length > 90 ? `${description.length} de 120 caracteres` : 'Opcional'}
        error={errors.description}
      >
        {({ id, describedBy, invalid }) => (
          <input
            id={id}
            className="input"
            maxLength={120}
            placeholder={kind === 'income' ? 'Ej. Pago de cliente' : 'Ej. Supermercado'}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            aria-describedby={describedBy}
            aria-invalid={invalid || undefined}
          />
        )}
      </Field>

      <Field label="Fecha" error={errors.occurred_on}>
        {({ id, describedBy, invalid }) => (
          <input
            id={id}
            type="date"
            className="input"
            max={todayCR()}
            value={date}
            onChange={(e) => setDate(e.target.value)}
            aria-describedby={describedBy}
            aria-invalid={invalid || undefined}
            required
          />
        )}
      </Field>

      <FormError message={formError} />

      <button type="submit" className="btn btn-primary w-full" disabled={busy}>
        {busy ? 'Guardando…' : editing ? 'Guardar cambios' : 'Guardar movimiento'}
      </button>
    </form>
  )
}
