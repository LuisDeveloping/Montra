import { NavLink, Outlet } from 'react-router'
import { useAuth } from '../state/auth'
import { useData } from '../state/data'
import { IconAccounts, IconLogout, IconMovements, IconSavings, IconSummary } from './icons'

const NAV = [
  { to: '/', label: 'Resumen', icon: IconSummary, end: true },
  { to: '/movimientos', label: 'Movimientos', icon: IconMovements, end: false },
  { to: '/cuentas', label: 'Cuentas', icon: IconAccounts, end: false },
  { to: '/ahorros', label: 'Ahorros', icon: IconSavings, end: false },
]

export function Wordmark({ className = '' }: { className?: string }) {
  return (
    <span className={`inline-flex items-center gap-2.5 ${className}`}>
      <svg viewBox="0 0 32 32" className="size-8" aria-hidden="true">
        <rect width="32" height="32" rx="9" fill="var(--color-green)" />
        <path
          d="M8 23V10l8 8 8-8v13"
          fill="none"
          stroke="var(--color-paper)"
          strokeWidth="3"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      <span className="text-[1.375rem] font-extrabold tracking-[-0.03em]">Montra</span>
    </span>
  )
}

export function Layout() {
  const { session, signOut } = useAuth()
  const { toastMessage } = useData()
  const user = session?.user
  const meta = (user?.user_metadata ?? {}) as { full_name?: string; name?: string }
  const displayName = meta.full_name || meta.name || user?.email?.split('@')[0] || ''

  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[15.5rem_1fr]">
      <a
        href="#contenido"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-full focus:bg-surface focus:px-4 focus:py-2"
      >
        Saltar al contenido
      </a>

      {/* Barra lateral (escritorio) */}
      <aside className="sticky top-0 hidden h-dvh flex-col border-r border-line-soft bg-surface/60 px-4 py-7 lg:flex">
        <Wordmark className="px-2" />
        <nav aria-label="Principal" className="mt-10 grid gap-1">
          {NAV.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex h-11 items-center gap-3 rounded-[10px] px-3 text-[0.9375rem] transition-colors ${
                  isActive ? 'bg-green-soft font-semibold text-green-deep' : 'text-ink-soft hover:bg-paper hover:text-ink'
                }`
              }
            >
              <Icon />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto border-t border-line-soft px-2 pt-5">
          <p className="truncate font-semibold">{displayName}</p>
          <p className="truncate text-sm text-ink-faint">{user?.email}</p>
          <button
            type="button"
            onClick={() => void signOut()}
            className="-ml-1 mt-4 inline-flex items-center gap-2 rounded-full px-1 py-1 text-sm text-ink-soft hover:text-ink"
          >
            <IconLogout size={17} /> Cerrar sesión
          </button>
        </div>
      </aside>

      {/* Barra superior (móvil) */}
      <header className="sticky top-0 z-20 flex items-center justify-between border-b border-line-soft bg-paper/90 px-4 py-3 backdrop-blur lg:hidden">
        <Wordmark />
        <button type="button" onClick={() => void signOut()} className="icon-btn" aria-label="Cerrar sesión">
          <IconLogout />
        </button>
      </header>

      <main id="contenido" className="px-4 pb-28 pt-6 sm:px-8 lg:px-12 lg:pb-16 lg:pt-11">
        <div className="mx-auto max-w-[72rem]">
          <Outlet />
        </div>
      </main>

      {/* Navegación inferior (móvil) */}
      <nav
        aria-label="Principal"
        className="fixed inset-x-0 bottom-0 z-20 grid grid-cols-4 border-t border-line-soft bg-surface pb-[env(safe-area-inset-bottom)] lg:hidden"
      >
        {NAV.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) =>
              `flex flex-col items-center gap-1 py-2.5 text-[0.75rem] ${isActive ? 'font-semibold text-green' : 'text-ink-faint'}`
            }
          >
            <Icon size={20} />
            {label}
          </NavLink>
        ))}
      </nav>

      {toastMessage && (
        <div
          key={toastMessage.id}
          role="status"
          aria-live="polite"
          className="toast fixed bottom-24 left-1/2 z-50 -translate-x-1/2 rounded-full bg-ink px-5 py-3 text-sm font-medium text-paper shadow-lg lg:bottom-8"
        >
          {toastMessage.text}
        </div>
      )}
    </div>
  )
}

export function PageHeader({
  title,
  description,
  action,
}: {
  title: string
  description?: string
  action?: React.ReactNode
}) {
  return (
    <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-[2rem] font-extrabold leading-tight tracking-[-0.03em] sm:text-[2.375rem]">{title}</h1>
        {description && <p className="mt-1.5 max-w-prose text-ink-soft">{description}</p>}
      </div>
      {action}
    </div>
  )
}
