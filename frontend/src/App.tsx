import { Navigate, Route, Routes } from 'react-router'
import { Layout } from './components/Layout'
import { AccountsPage } from './pages/Accounts'
import { Login } from './pages/Login'
import { MovementsPage } from './pages/Movements'
import { SavingsPage } from './pages/Savings'
import { SummaryPage } from './pages/Summary'
import { useAuth } from './state/auth'
import { DataProvider } from './state/data'

export function App() {
  const { session, loading } = useAuth()

  if (loading) {
    return (
      <div role="status" className="grid min-h-dvh place-items-center text-ink-soft">
        Cargando Montra…
      </div>
    )
  }

  // RF-01: toda la aplicación requiere sesión.
  if (!session) return <Login />

  return (
    <DataProvider key={session.user.id}>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<SummaryPage />} />
          <Route path="movimientos" element={<MovementsPage />} />
          <Route path="cuentas" element={<AccountsPage />} />
          <Route path="ahorros" element={<Navigate to="/ahorros/bn" replace />} />
          <Route path="ahorros/:bank" element={<SavingsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </DataProvider>
  )
}
