import { useState, type FormEvent } from 'react'
import { Field } from '../components/fields'
import { Guilloche } from '../components/Guilloche'
import { Wordmark } from '../components/Layout'
import { FormError } from '../components/States'
import { useAuth } from '../state/auth'

/** RF-03: solo inicio de sesión; la cuenta se crea manualmente en Supabase. */
export function Login() {
  const { signIn } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!email.trim() || !password) {
      setError('Escribe tu correo y tu contraseña.')
      return
    }
    setBusy(true)
    setError(await signIn(email.trim(), password))
    setBusy(false)
  }

  return (
    <div className="relative grid min-h-dvh place-items-center overflow-hidden px-4 py-10">
      <Guilloche className="pointer-events-none absolute -right-40 -top-40 size-[44rem] opacity-60 sm:-right-24" />
      <div className="relative w-full max-w-[24rem]">
        <Wordmark />
        <h1 className="mt-10 text-[2rem] font-extrabold leading-tight tracking-[-0.03em]">Inicia sesión</h1>
        <p className="mt-1.5 text-ink-soft">Tus cuentas del BN y del BAC, en colones y al día.</p>

        <form onSubmit={submit} noValidate className="panel mt-8 grid gap-5 p-6">
          <Field label="Correo">
            {({ id }) => (
              <input
                id={id}
                type="email"
                className="input"
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            )}
          </Field>
          <Field label="Contraseña">
            {({ id }) => (
              <input
                id={id}
                type="password"
                className="input"
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            )}
          </Field>
          <FormError message={error} />
          <button type="submit" className="btn btn-primary w-full" disabled={busy}>
            {busy ? 'Entrando…' : 'Iniciar sesión'}
          </button>
        </form>
      </div>
    </div>
  )
}
