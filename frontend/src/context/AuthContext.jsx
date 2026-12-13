import { createContext, useContext, useEffect, useState } from 'react'
import * as api from '../api/index.js'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem('token'))

  // Só decide o que o menu mostra; quem protege as rotas é a API.
  const [admin, setAdmin] = useState(false)
  useEffect(() => {
    if (!token) return undefined
    let vigente = true
    Promise.resolve()
      .then(() => api.quemSou())
      .then((eu) => vigente && setAdmin(Boolean(eu.admin)))
      .catch(() => {})
    return () => {
      vigente = false
    }
  }, [token])

  async function entrar(username, password) {
    try {
      const data = await api.login(username, password)
      const novoToken = data.access_token
      localStorage.setItem('token', novoToken)
      setToken(novoToken)
      return { sucesso: true }
    } catch (err) {
      const mensagem =
        err.response?.data?.detail ?? 'Erro ao conectar com o servidor.'
      return { sucesso: false, erro: mensagem }
    }
  }

  function sair() {
    localStorage.removeItem('token')
    setToken(null)
    setAdmin(false)
  }

  return (
    <AuthContext.Provider value={{ token, admin, entrar, sair }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth deve ser usado dentro de AuthProvider')
  return ctx
}
