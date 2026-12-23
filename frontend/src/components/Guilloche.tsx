import { useMemo } from 'react'

/**
 * Roseta guilloche como las líneas de seguridad de los billetes de colones:
 * anillos ondulados con la fase desplazada que se entrelazan. Se dibuja una vez al cargar.
 */
function waveRing(cx: number, cy: number, base: number, amp: number, lobes: number, phase: number): string {
  const steps = 900
  let path = ''
  for (let i = 0; i <= steps; i++) {
    const t = (i / steps) * Math.PI * 2
    const r = base + amp * Math.sin(lobes * t + phase)
    const x = cx + r * Math.cos(t)
    const y = cy + r * Math.sin(t)
    path += `${i === 0 ? 'M' : 'L'}${x.toFixed(2)} ${y.toFixed(2)}`
  }
  return `${path}Z`
}

export function Guilloche({ className = '' }: { className?: string }) {
  const paths = useMemo(() => {
    const out: { d: string; tone: 'gold' | 'green' }[] = []
    // Banda exterior: 14 anillos de 18 lóbulos.
    for (let k = 0; k < 14; k++) {
      out.push({ d: waveRing(200, 200, 150, 22, 18, (k * Math.PI) / 14), tone: k % 2 ? 'green' : 'gold' })
    }
    // Banda interior: 10 anillos de 12 lóbulos, más cerrados.
    for (let k = 0; k < 10; k++) {
      out.push({ d: waveRing(200, 200, 88, 16, 12, (k * Math.PI) / 10), tone: k % 2 ? 'gold' : 'green' })
    }
    // Centro.
    for (let k = 0; k < 6; k++) {
      out.push({ d: waveRing(200, 200, 38, 10, 8, (k * Math.PI) / 6), tone: 'green' })
    }
    return out
  }, [])

  return (
    <svg viewBox="0 0 400 400" className={`guilloche ${className}`} aria-hidden="true">
      {paths.map((p, i) => (
        <path
          key={i}
          d={p.d}
          pathLength={1}
          fill="none"
          stroke={p.tone === 'gold' ? 'var(--color-gold)' : 'var(--color-green)'}
          strokeOpacity={p.tone === 'gold' ? 0.5 : 0.28}
          strokeWidth={0.6}
          style={{ animationDelay: `${i * 35}ms` }}
        />
      ))}
    </svg>
  )
}
