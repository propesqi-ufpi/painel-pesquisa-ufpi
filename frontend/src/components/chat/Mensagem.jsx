import { memo } from 'react'
import { ThumbsDown, ThumbsUp } from 'lucide-react'
import Markdown from './Markdown'

function Fonte({ fonte }) {
  const rotulo = `[${fonte.n}] ${fonte.documento}, p. ${fonte.pagina}`
  if (!/^https?:/.test(fonte.url)) return <span>{rotulo}</span>
  return (
    <a
      href={`${fonte.url}#page=${fonte.pagina}`}
      target="_blank"
      rel="noreferrer"
      className="text-azul underline underline-offset-2"
    >
      {rotulo}
    </a>
  )
}

function Mensagem({ mensagem, aoAvaliar, emFluxo = false }) {
  if (mensagem.papel === 'usuario') {
    return (
      <li className="self-end max-w-[85%] rounded-2xl rounded-br-sm bg-azul text-sobre-azul px-4 py-2.5 text-sm whitespace-pre-wrap break-words">
        <span className="sr-only">Você: </span>
        {mensagem.texto}
      </li>
    )
  }
  const fontes = mensagem.fontes ?? []
  return (
    <li className="self-start max-w-[95%] sm:max-w-[85%] rounded-2xl rounded-bl-sm bg-superficie border border-borda px-4 py-3 text-sm break-words">
      <span className="sr-only">Assistente: </span>
      {/* Enquanto chega, texto puro: Markdown pela metade embaralha a tela. */}
      {emFluxo ? (
        <p className="whitespace-pre-wrap leading-relaxed">{mensagem.texto}</p>
      ) : (
        <Markdown texto={mensagem.texto} fontes={mensagem.fontes} />
      )}

      {fontes.length > 0 && (
        <div className="mt-3 border-t border-borda pt-2 text-xs text-texto-suave">
          <p className="font-medium">
            {fontes.some((f) => f.citada) ? 'Fontes' : 'Trechos consultados (confira nos documentos)'}
          </p>
          <ul className="mt-1 space-y-1">
            {fontes.map((f) => (
              <li key={f.n}>
                <Fonte fonte={f} />
              </li>
            ))}
          </ul>
        </div>
      )}

      {mensagem.id && (
        <div className="mt-2 flex gap-1">
          {[
            [1, ThumbsUp, 'Resposta útil'],
            [-1, ThumbsDown, 'Resposta não ajudou'],
          ].map(([nota, Icone, rotulo]) => (
            <button
              key={nota}
              type="button"
              aria-label={rotulo}
              title={rotulo}
              aria-pressed={mensagem.avaliacao === nota}
              onClick={() => aoAvaliar(mensagem, mensagem.avaliacao === nota ? 0 : nota)}
              className={`rounded-md p-1.5 transition-colors hover:bg-azul-suave focus:outline-none focus-visible:ring-2 focus-visible:ring-ouro ${mensagem.avaliacao === nota ? 'bg-azul-suave text-azul' : 'text-texto-suave'}`}
            >
              <Icone className="w-4 h-4" aria-hidden="true" />
            </button>
          ))}
        </div>
      )}
    </li>
  )
}

// Só redesenha a mensagem que mudou: a que está chegando muda a cada quadro.
export default memo(Mensagem)
