import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { api, ApiError } from '../lib/api'
import { formatCRC, normalizeAmountInput, todayCR } from '../lib/format'
import type { Account } from '../lib/types'
import { useApi, useData } from '../state/data'
import { AmountInput, Field } from './fields'
import { IconTransfer } from './icons'
import { FormError, LoadingBlock } from './States'

type Errors = Partial<
  Record<'from_account_id' | 'to_account_id' | 'amount' | 'description' | 'occurred_on', string>
>

/** Transferencia entre la cuenta del BN y la Planilla del BAC (v1.1, RF-60, RF-61). */
export function AccountTransferForm({ onDone }: { onDone?: () => void }) {
  const accounts = useApi(() => api.accounts(), [])

  if (accounts.loading && !accounts.data) return <LoadingBlock rows={2} />
  if (accounts.data && accounts.data.length < 2) {
    return (
      <p className="text-sm text-ink-soft">
        Para transferir entre cuentas necesitas tener creadas la cuenta del BN y la Planilla del BAC.{' '}
        <Link to="/cuentas" className="font-semibold text-green underline underline-offset-2" onClick={onDone}>
          Ir a Cuentas
        </Link>
      </p>
    )
  }
  if (!accounts.data) return <FormError message={accounts.error?.message ?? 'No se pudieron cargar las cuentas.'} />
  return <TransferFields accounts={accounts.data} onDone={onDone} />
}

function TransferFields({ accounts, onDone }: { accounts: Account[]; onDone?: () => void }) {
  const { invalidate, toast } = useData()
  const [fromId, setFromId] = useState(accounts[0]?.id ?? '')
  const [toId, setToId] = useState(accounts[1]?.id ?? '')
  const [amount, setAmount] = useState('')
  const [description, setDescription] = useState('')
  const [date, setDate] = useState(todayCR())
  const [errors, setErrors] = useState<Errors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const from = accounts.find((a) => a.id === fromId)
  const destinations = accounts.filter((a) => a.id !== fromId)

  function changeFrom(next: string) {
    setFromId(next)
    if (next === toId) setToId(accounts.find((a) => a.id !== next)?.id ?? '')
  }

  function swap() {
    setFromId(toId)
    setToId(fromId)
  }

  async function submit(e: FormEvent) {
    e.preventDefault()
    const next: Errors = {}
    const normalized = normalizeAmountInput(amount)
    if (!normalized || /^0+\.00$/.test(normalized)) next.amount = 'Escribe un monto mayor que cero, con hasta 2 decimales.'
    if (!fromId) next.from_account_id = 'Elige la cuenta de origen.'
    if (!toId || toId === fromId) next.to_account_id = 'Elige una cuenta de destino distinta de la de origen.'
    if (date > todayCR()) next.occurred_on = 'La fecha no puede ser futura.'
    setErrors(next)
    setFormError(null)
    if (Object.keys(next).length > 0 || !normalized) return

    setBusy(true)
    try {
      await api.createAccountTransfer({
        from_account_id: fromId,
        to_account_id: toId,
        amount: normalized,
        description: description.trim() || null,
        occurred_on: date,
      })
      toast('Transferencia registrada')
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
    <form onSubmit={submit} noValidate className="grid gap-5">
      <div className="grid items-end gap-3 sm:grid-cols-[1fr_auto_1fr]">
        <Field label="Desde" error={errors.from_account_id}>
          {({ id, describedBy, invalid }) => (
            <select
              id={id}
              className="input"
              value={fromId}
              onChange={(e) => changeFrom(e.target.value)}
              aria-describedby={describedBy}
              aria-invalid={invalid || undefined}
            >
              {accounts.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.bank} · {a.name}
                </option>
              ))}
            </select>
          )}
        </Field>
        <button
          type="button"
          className="icon-btn mb-0.5 justify-self-center border border-line"
          onClick={swap}
          aria-label="Invertir origen y destino"
          title="Invertir origen y destino"
        >
          <IconTransfer size={17} />
        </button>
        <Field label="Hacia" error={errors.to_account_id}>
          {({ id, describedBy, invalid }) => (
            <select
              id={id}
              className="input"
              value={toId}
              onChange={(e) => setToId(e.target.value)}
              aria-describedby={describedBy}
              aria-invalid={invalid || undefined}
            >
              {destinations.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.bank} · {a.name}
                </option>
              ))}
            </select>
          )}
        </Field>
      </div>

      <Field
        label="Monto"
        hint={from ? `Disponible en ${from.name}: ${formatCRC(from.balance)}` : undefined}
        error={errors.amount}
      >
        {({ id, describedBy, invalid }) => (
          <AmountInput id={id} value={amount} onChange={setAmount} describedBy={describedBy} invalid={invalid} />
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
            placeholder="Ej. Para pagar el marchamo"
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

      <p className="text-[0.8125rem] text-ink-faint">
        No cuenta como ingreso ni gasto: solo mueve el saldo de una cuenta a la otra. Si el banco cobró comisión,
        regístrala aparte como un gasto.
      </p>

      <FormError message={formError} />

      <button type="submit" className="btn btn-primary w-full" disabled={busy}>
        {busy ? 'Transfiriendo…' : 'Transferir'}
      </button>
    </form>
  )
}
