import type { Bank } from '../lib/types'

const STYLES: Record<Bank | 'BCR', string> = {
  BN: 'bg-green-soft text-green-deep',
  BAC: 'bg-gold-soft text-[#6f5422]',
  BCR: 'bg-paper-deep text-ink-faint',
}

export function BankTag({ bank, className = '' }: { bank: Bank | 'BCR'; className?: string }) {
  return (
    <span
      className={`inline-flex h-5 items-center rounded-full px-2 text-[0.6875rem] font-bold tracking-wide ${STYLES[bank]} ${className}`}
    >
      {bank}
    </span>
  )
}
