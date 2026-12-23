// Formato de colones y fechas. Solo presentación: nunca se calculan saldos aquí.

const THIN_SPACE = ' '

/** "238000.00" -> "₡238 000"; "1500.50" -> "₡1 500,50". Trabaja sobre texto, sin float. */
export function formatCRC(amount: string, opts: { sign?: '+' | '-' } = {}): string {
  const negative = amount.startsWith('-')
  const clean = negative ? amount.slice(1) : amount
  const [intPart = '0', decPart = '00'] = clean.split('.')
  const grouped = intPart.replace(/\B(?=(\d{3})+(?!\d))/g, THIN_SPACE)
  const decimals = decPart.padEnd(2, '0').slice(0, 2)
  const body = decimals === '00' ? grouped : `${grouped},${decimals}`
  const sign = opts.sign ?? (negative ? '-' : '')
  return `${sign}₡${body}`
}

export function isZero(amount: string): boolean {
  return /^-?0+(\.0+)?$/.test(amount)
}

/** Convierte lo que escribe el usuario ("12 500,5", "12500.5") al formato del contrato ("12500.50"). */
export function normalizeAmountInput(raw: string): string | null {
  const compact = raw.replace(/[\s ₡]/g, '')
  if (!compact) return null
  let normalized = compact
  if (compact.includes(',') && !compact.includes('.')) {
    normalized = compact.replace(',', '.')
  } else {
    normalized = compact.replace(/,/g, '')
  }
  if (!/^\d{1,12}(\.\d{1,2})?$/.test(normalized)) return null
  const [i = '0', d = ''] = normalized.split('.')
  return `${i.replace(/^0+(?=\d)/, '')}.${d.padEnd(2, '0')}`
}

const MONTHS_SHORT = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sept', 'oct', 'nov', 'dic']
const MONTHS_LONG = [
  'enero',
  'febrero',
  'marzo',
  'abril',
  'mayo',
  'junio',
  'julio',
  'agosto',
  'septiembre',
  'octubre',
  'noviembre',
  'diciembre',
]

/** Hoy en America/Costa_Rica como YYYY-MM-DD (valor por defecto de los formularios). */
export function todayCR(): string {
  return new Intl.DateTimeFormat('en-CA', {
    timeZone: 'America/Costa_Rica',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(new Date())
}

/** "2026-11-16" -> "16 nov" (o "16 nov 2025" si es de otro año). */
export function formatShortDate(isoDate: string): string {
  const [y, m, d] = isoDate.split('-').map(Number)
  if (!y || !m || !d) return isoDate
  const currentYear = Number(todayCR().slice(0, 4))
  const base = `${d} ${MONTHS_SHORT[m - 1]}`
  return y === currentYear ? base : `${base} ${y}`
}

export function formatLongDate(isoDate: string): string {
  const [y, m, d] = isoDate.slice(0, 10).split('-').map(Number)
  if (!y || !m || !d) return isoDate
  return `${d} de ${MONTHS_LONG[m - 1]} de ${y}`
}

export function monthName(month: number): string {
  return MONTHS_LONG[month - 1] ?? ''
}

export function plural(count: number, one: string, many: string): string {
  return `${count} ${count === 1 ? one : many}`
}
