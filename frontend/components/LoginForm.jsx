import { useState } from 'react'

export default function LoginForm({ onLogin }) {
  const [username, setUsername] = useState('admin')
  const [password, setPassword] = useState('admin123')
  const [error, setError] = useState('')

  const submit = async (e) => {
    e.preventDefault()
    try {
      setError('')
      await onLogin(username, password)
    } catch {
      setError('Invalid credentials')
    }
  }

  return (
    <form onSubmit={submit} className="mx-auto mt-32 max-w-sm space-y-4 rounded-xl bg-slate-900 p-6 text-white">
      <h1 className="text-2xl font-bold">Smart Missing Person Alert</h1>
      <input className="w-full rounded bg-slate-800 p-2" value={username} onChange={(e) => setUsername(e.target.value)} />
      <input className="w-full rounded bg-slate-800 p-2" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
      {error && <p className="text-sm text-red-400">{error}</p>}
      <button className="w-full rounded bg-indigo-500 p-2 font-semibold">Login</button>
      <p className="text-xs text-slate-300">Try admin/admin123 or viewer/viewer123</p>
    </form>
  )
}
