import { useState } from 'react'
import { api, ApiError } from '../lib/api'
import { formatCRC, formatShortDate } from '../lib/format'
import type { HistoryItem } from '../lib/types'
import { useData } from '../state/data'
import { BankTag } from './BankTag'
import { ConfirmDialog, Dialog } from './Dialog'
import { IconIn, IconOut, IconPencil, IconTransfer, IconTrash } from './icons'
import { MovementForm } from './MovementForm'

function transferLabel(item: HistoryItem): string {
  const t = item.transfer
  if (!t) return ''
  const what = t.target.kind === 'envelope' ? 'sobre' : 'objetivo'
  if (t.closes_goal) return `Retiro total del objetivo ${t.target.name}`
  return t.direction === 'to_savings' ? `Al ${what} ${t.target.name}` : `Del ${what} ${t.target.name}`
}

function accountTransferLabel(item: HistoryItem): string {
  const t = item.account_transfer
  if (!t) return ''
  return `De ${t.from_account.name} a ${t.to_account.name}`
}

const DELETE_TEXT: Record<HistoryItem['type'], { title: string; message: string; toast: string }> = {
  income: {
    title: 'Eliminar movimiento',
    message: 'Los saldos se recalculan sin este movimiento. Se bloquea si algún saldo quedara en negativo.',
    toast: 'Movimiento eliminado',
  },
  expense: {
    title: 'Eliminar movimiento',
    message: 'Los saldos se recalculan sin este movimiento. Se bloquea si algún saldo quedara en negativo.',
    toast: 'Movimiento eliminado',
  },
  transfer: {
    title: 'Eliminar transferencia interna',
    message: 'El dinero vuelve a donde estaba antes de la transferencia. Se bloquea si algún saldo quedara en negativo.',
    toast: 'Transferencia eliminada',
  },
  account_transfer: {
    title: 'Eliminar transferencia entre cuentas',
    message:
      'El dinero vuelve a la cuenta de origen. Se bloquea si la cuenta de destino quedara en negativo.',
    toast: 'Transferencia eliminada',
  },
}

function Row({
  item,
  actions,
  onEdit,
  onDelete,
}: {
  item: HistoryItem
  actions: boolean
  onEdit: () => void
  onDelete: () => void
}) {
  const isTransfer = item.type === 'transfer'
  const isAccountTransfer = item.type === 'account_transfer'
  const title = isTransfer
    ? transferLabel(item)
    : isAccountTransfer
      ? item.description || accountTransferLabel(item)
      : item.description || item.category?.name || (item.type === 'income' ? 'Ingreso' : 'Gasto')

  const icon =
    item.type === 'income' ? (
      <span className="grid size-10 shrink-0 place-items-center rounded-full bg-green-soft text-green">
        <IconIn size={17} />
      </span>
    ) : item.type === 'expense' ? (
      <span className="grid size-10 shrink-0 place-items-center rounded-full bg-carmine-soft text-carmine">
        <IconOut size={17} />
      </span>
    ) : isAccountTransfer ? (
      <span className="grid size-10 shrink-0 place-items-center rounded-full bg-paper-deep text-ink-soft">
        <IconTransfer size={17} />
      </span>
    ) : (
      <span className="grid size-10 shrink-0 place-items-center rounded-full border border-dashed border-line text-ink-soft">
        <IconTransfer size={17} />
      </span>
    )

  const amount =
    item.type === 'income' ? (
      <span className="amount font-semibold text-green">{formatCRC(item.amount, { sign: '+' })}</span>
    ) : item.type === 'expense' ? (
      <span className="amount font-semibold text-carmine">{formatCRC(item.amount, { sign: '-' })}</span>
    ) : (
      <span className="amount font-semibold text-ink-soft">{formatCRC(item.amount)}</span>
    )

  const meta = isTransfer
    ? ['Transferencia interna', item.account.name]
    : isAccountTransfer
      ? ['Transferencia entre cuentas', item.description ? accountTransferLabel(item) : null]
      : [item.account.name, item.category?.name]

  return (
    <li className="flex items-center gap-3.5 py-3.5">
      {icon}
      <div className="min-w-0 flex-1">
        <p className="truncate font-medium">{title}</p>
        <p className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-[0.8125rem] text-ink-faint">
          <BankTag bank={item.account.bank} />
          {item.account_transfer && (
            <>
              <span aria-label="hacia">→</span>
              <BankTag bank={item.account_transfer.to_account.bank} />
            </>
          )}
          <span>{meta.filter(Boolean).join(', ')}</span>
          <span aria-hidden="true">·</span>
          <time dateTime={item.occurred_on}>{formatShortDate(item.occurred_on)}</time>
        </p>
      </div>
      <div className="text-right">{amount}</div>
      {actions && (
        <div className="flex shrink-0 items-center">
          {isTransfer || isAccountTransfer ? (
            <span className="inline-block size-9" aria-hidden="true" />
          ) : (
            <button type="button" className="icon-btn" onClick={onEdit} aria-label={`Editar ${title}`}>
              <IconPencil size={17} />
            </button>
          )}
          <button
            type="button"
            className="icon-btn"
            onClick={onDelete}
            disabled={item.transfer?.closes_goal}
            title={item.transfer?.closes_goal ? 'El retiro que cerró un objetivo no se puede eliminar.' : undefined}
            aria-label={`Eliminar ${title}`}
          >
            <IconTrash size={17} />
          </button>
        </div>
      )}
    </li>
  )
}

export function HistoryList({ items, actions = false }: { items: HistoryItem[]; actions?: boolean }) {
  const { invalidate, toast } = useData()
  const [editing, setEditing] = useState<HistoryItem | null>(null)
  const [deleting, setDeleting] = useState<HistoryItem | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function confirmDelete() {
    if (!deleting) return
    setBusy(true)
    setError(null)
    try {
      if (deleting.type === 'transfer') await api.deleteTransfer(deleting.id)
      else if (deleting.type === 'account_transfer') await api.deleteAccountTransfer(deleting.id)
      else await api.deleteMovement(deleting.id)
      toast(DELETE_TEXT[deleting.type].toast)
      setDeleting(null)
      invalidate()
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Ocurrió un error inesperado.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <ul className="divide-y divide-line-soft">
        {items.map((item) => (
          <Row
            key={`${item.type}-${item.id}`}
            item={item}
            actions={actions}
            onEdit={() => setEditing(item)}
            onDelete={() => {
              setError(null)
              setDeleting(item)
            }}
          />
        ))}
      </ul>

      <Dialog open={editing !== null} onClose={() => setEditing(null)} title="Editar movimiento">
        {editing && <MovementForm key={editing.id} editing={editing} onDone={() => setEditing(null)} />}
      </Dialog>

      <ConfirmDialog
        open={deleting !== null}
        title={DELETE_TEXT[deleting?.type ?? 'expense'].title}
        message={DELETE_TEXT[deleting?.type ?? 'expense'].message}
        confirmLabel="Eliminar"
        danger
        busy={busy}
        error={error}
        onConfirm={confirmDelete}
        onClose={() => setDeleting(null)}
      />
    </>
  )
}
