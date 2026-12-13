import { useState } from 'react'
import { Link } from 'react-router-dom'
import Documentos from '../components/assistente/Documentos'
import Interruptor from '../components/assistente/Interruptor'
import Orientacoes from '../components/assistente/Orientacoes'

const ABAS = [
  ['documentos', 'Documentos', Documentos],
  ['orientacoes', 'Orientações', Orientacoes],
]

export default function AdminAssistente() {
  const [aba, setAba] = useState('documentos')
  const Conteudo = ABAS.find(([id]) => id === aba)[2]

  return (
    <div className="max-w-4xl mx-auto space-y-3">
      <Interruptor />
      <div className="flex flex-wrap items-center gap-2">
        {ABAS.map(([id, rotulo]) => (
          <button
            key={id}
            type="button"
            aria-pressed={aba === id}
            onClick={() => setAba(id)}
            className={`rounded-lg px-4 py-2 text-sm font-medium ${aba === id ? 'bg-azul text-sobre-azul' : 'bg-superficie border border-borda'}`}
          >
            {rotulo}
          </button>
        ))}
        <Link to="/assistente" target="_blank" className="ml-auto text-sm text-azul underline">
          Abrir a conversa
        </Link>
      </div>
      <Conteudo />
    </div>
  )
}
