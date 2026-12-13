// Uma conversa na barra lateral, com o menu de renomear e apagar.
import { useState } from 'react'
import { Loader2, MoreHorizontal, Pencil, Trash2 } from 'lucide-react'

export default function ItemConversa({ titulo, ativa, respondendo, aoAbrir, aoRenomear, aoApagar }) {
  const [modo, setModo] = useState(null) // null | 'menu' | 'renomear'
  const [novo, setNovo] = useState(titulo)
  const opcao = 'flex items-center gap-1.5 rounded-md px-2 py-1 text-xs hover:bg-superficie-2'

  return (
    <li
      className={`rounded-lg ${ativa ? 'bg-azul-suave' : ''}`}
      onKeyDown={(e) => e.key === 'Escape' && setModo(null)}
    >
      {modo === 'renomear' ? (
        <form
          className="p-1.5"
          onSubmit={(e) => {
            e.preventDefault()
            aoRenomear(novo)
            setModo(null)
          }}
        >
          <input
            aria-label="Novo título"
            autoFocus
            maxLength={80}
            value={novo}
            onChange={(e) => setNovo(e.target.value)}
            onBlur={() => setModo(null)}
            className="w-full rounded-md border border-borda bg-superficie px-2 py-1 text-base sm:text-sm"
          />
          <p className="mt-1 text-xs text-texto-suave">Enter salva, Esc cancela.</p>
        </form>
      ) : (
        <div className="flex items-center">
          <button
            type="button"
            aria-current={ativa ? 'page' : undefined}
            onClick={aoAbrir}
            className="flex-1 min-w-0 truncate text-left text-sm px-2.5 py-2"
          >
            {titulo}
          </button>
          {respondendo && (
            <span role="status" className="shrink-0" title="Respondendo">
              <Loader2 className="w-4 h-4 animate-spin text-texto-suave" aria-hidden="true" />
              <span className="sr-only">Respondendo: {titulo}</span>
            </span>
          )}
          <button
            type="button"
            aria-label={`Opções da conversa: ${titulo}`}
            aria-expanded={modo === 'menu'}
            onClick={() => setModo(modo ? null : 'menu')}
            className="p-2 text-texto-suave hover:text-texto"
          >
            <MoreHorizontal className="w-4 h-4" aria-hidden="true" />
          </button>
        </div>
      )}
      {modo === 'menu' && (
        <div className="flex gap-1 px-1.5 pb-1.5">
          <button
            type="button"
            className={opcao}
            onClick={() => {
              setNovo(titulo)
              setModo('renomear')
            }}
          >
            <Pencil className="w-3.5 h-3.5" aria-hidden="true" /> Renomear
          </button>
          <button
            type="button"
            className={`${opcao} text-perigo`}
            onClick={() => {
              setModo(null)
              if (window.confirm(`Apagar a conversa "${titulo}"? Não dá para desfazer.`)) aoApagar()
            }}
          >
            <Trash2 className="w-3.5 h-3.5" aria-hidden="true" /> Apagar
          </button>
        </div>
      )}
    </li>
  )
}
