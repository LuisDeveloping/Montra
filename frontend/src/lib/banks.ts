import type { Bank } from './types'

export const BANK_NAMES: Record<Bank | 'BCR', string> = {
  BN: 'Banco Nacional',
  BAC: 'BAC Credomatic',
  BCR: 'Banco de Costa Rica',
}

export const BANK_ACCOUNT_HINT: Record<Bank, string> = {
  BN: 'Cuenta principal y sobres de ahorro',
  BAC: 'Planilla y BAC Objetivos',
}
