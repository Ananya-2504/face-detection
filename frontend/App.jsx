import { useState } from 'react'
import LoginForm from './components/LoginForm'
import Dashboard from './pages/Dashboard'
import { login } from './services/api'

export default function App() {
  const [auth, setAuth] = useState(null)

  const handleLogin = async (username, password) => {
    const data = await login(username, password)
    setAuth({ token: data.access_token, role: data.role })
  }

  if (!auth) {
    return <LoginForm onLogin={handleLogin} />
  }

  return <Dashboard auth={auth} onLogout={() => setAuth(null)} />
}
