// Tipos de los contratos de API v1.1 (página 5). Los montos llegan como texto.

export type Money = string
export type Bank = 'BN' | 'BAC'
export type MovementKind = 'income' | 'expense'
export type TransferDirection = 'to_savings' | 'from_savings'
export type GoalStatus = 'active' | 'closed'
export type HistoryType = 'income' | 'expense' | 'transfer' | 'account_transfer'
export type HistoryFilter = 'all' | 'income' | 'expense'

export interface Account {
  id: string
  bank: Bank
  name: string
  initial_balance: Money
  balance: Money
  month_income: Money
  month_expense: Money
  created_at: string
}

export interface Category {
  id: number
  kind: MovementKind
  name: string
  sort_order: number
}

export interface Movement {
  id: string
  account_id: string
  kind: MovementKind
  amount: Money
  category: { id: number; name: string }
  description: string | null
  occurred_on: string
  created_at: string
  updated_at: string
}

export interface HistoryItem {
  id: string
  type: HistoryType
  account: { id: string; bank: Bank; name: string }
  amount: Money
  category: { id: number; name: string } | null
  description: string | null
  occurred_on: string
  transfer: {
    direction: TransferDirection
    target: { kind: 'envelope' | 'goal'; id: string; name: string }
    closes_goal: boolean
  } | null
  /** Solo en type === 'account_transfer' (v1.1): account es el origen. */
  account_transfer: {
    from_account: AccountRef
    to_account: AccountRef
  } | null
}

export interface AccountRef {
  id: string
  bank: Bank
  name: string
}

export interface HistoryPage {
  items: HistoryItem[]
  total: number
  limit: number
  offset: number
}

export interface Summary {
  total_balance: Money
  accounts_count: number
  month: { year: number; month: number; income: Money; expense: Money; available_to_save: Money }
}

export interface Envelope {
  id: string
  name: string
  balance: Money
}

export interface Goal {
  id: string
  name: string
  target_date: string | null
  status: GoalStatus
  closed_at: string | null
  balance: Money
}

export interface SavingsAccount {
  id: string
  name: string
  balance: Money
}

export interface SavingsBN {
  account: SavingsAccount | null
  envelopes: Envelope[]
  total: Money
}

export interface SavingsBAC {
  account: SavingsAccount | null
  goals: { active: Goal[]; closed: Goal[] }
  total: Money
}

export interface Transfer {
  id: string
  direction: TransferDirection
  amount: Money
  occurred_on: string
  closes_goal: boolean
  envelope_id: string | null
  goal_id: string | null
  created_at: string
}

export interface MovementInput {
  account_id: string
  kind: MovementKind
  amount: Money
  category_id: number
  description?: string | null
  occurred_on?: string
}

export interface AccountTransfer {
  id: string
  from_account_id: string
  to_account_id: string
  amount: Money
  description: string | null
  occurred_on: string
  created_at: string
}

export interface AccountTransferInput {
  from_account_id: string
  to_account_id: string
  amount: Money
  description?: string | null
  occurred_on?: string
}
