import { supabase } from './supabase'
import type {
  Account,
  AccountTransfer,
  AccountTransferInput,
  Bank,
  Category,
  Envelope,
  Goal,
  HistoryFilter,
  HistoryPage,
  Movement,
  MovementInput,
  MovementKind,
  SavingsBAC,
  SavingsBN,
  Summary,
  Transfer,
} from './types'

const BASE = '/api/v1'

export interface FieldError {
  field: string
  message: string
}

export class ApiError extends Error {
  status: number
  code: string
  details: FieldError[]

  constructor(status: number, code: string, message: string, details: FieldError[] = []) {
    super(message)
    this.status = status
    this.code = code
    this.details = details
  }
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const { data } = await supabase.auth.getSession()
  const token = data.session?.access_token
  if (!token) {
    throw new ApiError(401, 'unauthorized', 'La sesión no es válida o expiró.')
  }

  let response: Response
  try {
    response = await fetch(`${BASE}${path}`, {
      method,
      headers: {
        Authorization: `Bearer ${token}`,
        ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
      },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError(0, 'network_error', 'No hay conexión con el servidor de Montra. Revisa que el backend esté encendido.')
  }

  if (response.status === 204) return undefined as T

  const payload: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    const err = (payload as { error?: { code?: string; message?: string; details?: FieldError[] } } | null)?.error
    if (response.status === 401) {
      await supabase.auth.signOut({ scope: 'local' })
    }
    throw new ApiError(
      response.status,
      err?.code ?? 'http_error',
      err?.message ?? 'Ocurrió un error inesperado.',
      err?.details ?? [],
    )
  }
  return payload as T
}

function qs(params: Record<string, string | number | undefined>): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== '') search.set(key, String(value))
  }
  const text = search.toString()
  return text ? `?${text}` : ''
}

export const api = {
  summary: () => request<Summary>('GET', '/summary'),

  accounts: () => request<Account[]>('GET', '/accounts'),
  createAccount: (body: { bank: Bank; name: string; initial_balance: string }) =>
    request<Account>('POST', '/accounts', body),
  updateAccount: (id: string, body: { name?: string; initial_balance?: string }) =>
    request<Account>('PATCH', `/accounts/${id}`, body),
  deleteAccount: (id: string) => request<void>('DELETE', `/accounts/${id}`),

  categories: (kind?: MovementKind) => request<Category[]>('GET', `/categories${qs({ kind })}`),

  history: (params: { type?: HistoryFilter; bank?: Bank; q?: string; limit?: number; offset?: number }) =>
    request<HistoryPage>('GET', `/movements${qs(params)}`),
  movement: (id: string) => request<Movement>('GET', `/movements/${id}`),
  createMovement: (body: MovementInput) => request<Movement>('POST', '/movements', body),
  updateMovement: (id: string, body: Partial<MovementInput>) => request<Movement>('PATCH', `/movements/${id}`, body),
  deleteMovement: (id: string) => request<void>('DELETE', `/movements/${id}`),
  deleteTransfer: (id: string) => request<void>('DELETE', `/transfers/${id}`),

  savingsBN: () => request<SavingsBN>('GET', '/savings/bn'),
  createEnvelope: (name: string) => request<Envelope>('POST', '/envelopes', { name }),
  renameEnvelope: (id: string, name: string) => request<Envelope>('PATCH', `/envelopes/${id}`, { name }),
  deleteEnvelope: (id: string) => request<void>('DELETE', `/envelopes/${id}`),
  depositEnvelope: (id: string, amount: string, occurred_on: string) =>
    request<Transfer>('POST', `/envelopes/${id}/deposit`, { amount, occurred_on }),
  withdrawEnvelope: (id: string, amount: string, occurred_on: string) =>
    request<Transfer>('POST', `/envelopes/${id}/withdraw`, { amount, occurred_on }),

  savingsBAC: () => request<SavingsBAC>('GET', '/savings/bac'),
  createGoal: (name: string, target_date: string | null) => request<Goal>('POST', '/goals', { name, target_date }),
  updateGoal: (id: string, body: { name?: string; target_date?: string | null }) =>
    request<Goal>('PATCH', `/goals/${id}`, body),
  deleteGoal: (id: string) => request<void>('DELETE', `/goals/${id}`),
  depositGoal: (id: string, amount: string, occurred_on: string) =>
    request<Transfer>('POST', `/goals/${id}/deposit`, { amount, occurred_on }),
  withdrawAllGoal: (id: string, occurred_on: string) =>
    request<Transfer>('POST', `/goals/${id}/withdraw-all`, { occurred_on }),

  createAccountTransfer: (body: AccountTransferInput) => request<AccountTransfer>('POST', '/account-transfers', body),
  deleteAccountTransfer: (id: string) => request<void>('DELETE', `/account-transfers/${id}`),
}
