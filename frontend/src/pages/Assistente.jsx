import { useEffect, useRef, useState } from 'react'
import { Menu, Plus, SendHorizontal, Square, Trash2, X } from 'lucide-react'
import * as chat from '../api/chat'
import Mensagem from '../components/chat/Mensagem'
import { Brasao } from '../components/Marca'
import SeletorTema from '../components/SeletorTema'

const CHAVE = 'chat.conversas' // só neste navegador: [{ id, titulo }]
const EXEMPLOS = [
  'Até quando vai a inscrição do PIBITI 2026?',
  'Quais os requisitos para ser bolsista do PIBIC?',
  'Como cadastrar um projeto de pesquisa?',
]

function lerConversas() {
  try {
    return JSON.parse(localStorage.getItem(CHAVE)) ?? []
  } catch {
    return []
  }
}

export default function Assistente() {
  const [conversas, setConversas] = useState(lerConversas)
  const [atual, setAtual] = useState(null)
  const [mensagens, setMensagens] = useState([])
  const [texto, setTexto] = useState('')
  const [parcial, setParcial] = useState(null) // null: nada sendo respondido
  const [erro, setErro] = useState('')
  const [gaveta, setGaveta] = useState(false)
  const controle = useRef(null)
  const fim = useRef(null)
  const respondendo = parcial !== null

  useEffect(() => {
    try {
      localStorage.setItem(CHAVE, JSON.stringify(conversas))
    } catch {
      // Sem storage, o histórico vale só enquanto a página estiver aberta.
    }
  }, [conversas])

  useEffect(() => {
    fim.current?.scrollIntoView?.({ block: 'end' })
  }, [mensagens, parcial])

  useEffect(() => () => controle.current?.abort(), [])

  function interromper() {
    controle.current?.abort()
    controle.current = null
    setParcial(null)
  }

  function nova() {
    interromper()
    setAtual(null)
    setMensagens([])
    setErro('')
    setGaveta(false)
  }

  async function abrir(id) {
    nova()
    setAtual(id)
    try {
      setMensagens((await chat.lerSessao(id)).mensagens)
    } catch (e) {
      if (e.status === 404) setConversas((c) => c.filter((x) => x.id !== id))
      setErro(e.message)
    }
  }

  async function apagar(id) {
    try {
      await chat.apagarSessao(id)
    } catch (e) {
      if (e.status !== 404) return setErro(e.message)
    }
    setConversas((c) => c.filter((x) => x.id !== id))
    if (id === atual) nova()
  }

  async function enviar(pergunta) {
    pergunta = pergunta.trim()
    if (!pergunta || respondendo) return
    setErro('')
    setTexto('')
    setParcial('')
    setMensagens((m) => [...m, { papel: 'usuario', texto: pergunta }])
    const meu = new AbortController()
    controle.current = meu
    // Se outra conversa foi aberta no meio do caminho, a resposta é descartada.
    const vigente = () => controle.current === meu
    try {
      let id = atual
      if (!id) {
        id = (await chat.criarSessao()).id
        if (!vigente()) return
        setAtual(id)
        setConversas((c) => [{ id, titulo: pergunta.slice(0, 80) }, ...c])
      }
      const final = await chat.perguntar(id, pergunta, {
        signal: meu.signal,
        aoPedaco: (p) => vigente() && setParcial((atualizado) => atualizado + p),
      })
      if (vigente()) setMensagens((m) => [...m, final])
    } catch (e) {
      if (vigente()) {
        setErro(e.message)
        setTexto(pergunta)
      }
    } finally {
      if (vigente()) {
        controle.current = null
        setParcial(null)
      }
    }
  }

  async function avaliar(mensagem, nota) {
    try {
      await chat.avaliar(atual, mensagem.id, nota)
      setMensagens((m) => m.map((x) => (x.id === mensagem.id ? { ...x, avaliacao: nota || null } : x)))
    } catch (e) {
      setErro(e.message)
    }
  }

  return (
    <div className="h-dvh flex flex-col bg-fundo text-texto">
      <header className="bg-faixa border-b-[3px] border-ouro px-3 py-2 flex items-center gap-3">
        <button
          type="button"
          className="md:hidden text-white p-1.5"
          aria-label={gaveta ? 'Fechar conversas' : 'Ver conversas'}
          aria-expanded={gaveta}
          onClick={() => setGaveta(!gaveta)}
        >
          {gaveta ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
        <Brasao tamanho="sm" />
        <div className="min-w-0 flex-1 leading-tight">
          <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-white/75">UFPI · PROPESQI</p>
          <h1 className="text-sm font-semibold text-white truncate">Assistente de Pesquisa</h1>
        </div>
        <SeletorTema variante="faixa" />
      </header>

      <div className="flex-1 min-h-0 flex">
        <nav
          aria-label="Conversas"
          className={`${gaveta ? 'flex' : 'hidden'} md:flex flex-col w-full md:w-64 shrink-0 border-r border-borda bg-superficie p-3 gap-2 overflow-y-auto`}
        >
          <button
            type="button"
            onClick={nova}
            className="flex items-center justify-center gap-2 rounded-lg bg-azul text-sobre-azul py-2 text-sm font-semibold hover:opacity-90"
          >
            <Plus className="w-4 h-4" aria-hidden="true" /> Nova conversa
          </button>
          <ul className="space-y-1">
            {conversas.map((c) => (
              <li key={c.id} className={`flex items-center rounded-lg ${c.id === atual ? 'bg-azul-suave' : ''}`}>
                <button
                  type="button"
                  aria-current={c.id === atual ? 'page' : undefined}
                  onClick={() => abrir(c.id)}
                  className="flex-1 min-w-0 truncate text-left text-sm px-2.5 py-2"
                >
                  {c.titulo}
                </button>
                <button
                  type="button"
                  aria-label={`Apagar conversa: ${c.titulo}`}
                  onClick={() => apagar(c.id)}
                  className="p-2 text-texto-suave hover:text-perigo"
                >
                  <Trash2 className="w-4 h-4" aria-hidden="true" />
                </button>
              </li>
            ))}
          </ul>
          <p className="mt-auto text-xs text-texto-suave">
            As conversas ficam ligadas a este navegador, sem identificar você. Não escreva CPF,
            matrícula ou outros dados pessoais.
          </p>
        </nav>

        <main className={`${gaveta ? 'hidden md:flex' : 'flex'} flex-1 min-w-0 flex-col`}>
          <div className="flex-1 overflow-y-auto px-3 py-4">
            <div className="max-w-3xl mx-auto">
              {mensagens.length === 0 && !respondendo && (
                <div className="text-center mt-8">
                  <h2 className="text-lg font-semibold">Pergunte sobre os programas de iniciação científica</h2>
                  <p className="mt-2 text-sm text-texto-suave">
                    As respostas saem de editais, aditivos e resoluções da PROPESQI.
                  </p>
                  <ul className="mt-5 flex flex-col items-center gap-2">
                    {EXEMPLOS.map((e) => (
                      <li key={e}>
                        <button
                          type="button"
                          onClick={() => enviar(e)}
                          className="rounded-full border border-borda bg-superficie px-4 py-2 text-sm hover:bg-azul-suave"
                        >
                          {e}
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              <ol className="flex flex-col gap-3" aria-live="polite" aria-busy={respondendo}>
                {mensagens.map((m, i) => (
                  <Mensagem key={m.id ?? `p${i}`} mensagem={m} aoAvaliar={avaliar} />
                ))}
                {respondendo && (
                  <Mensagem emFluxo mensagem={{ papel: 'assistente', texto: parcial || 'Consultando os documentos…' }} />
                )}
              </ol>
              <div ref={fim} />
            </div>
          </div>

          <form
            className="border-t border-borda bg-superficie px-3 py-3"
            onSubmit={(e) => {
              e.preventDefault()
              enviar(texto)
            }}
          >
            <div className="max-w-3xl mx-auto">
              {erro && (
                <p role="alert" className="mb-2 text-xs text-perigo">
                  {erro}
                </p>
              )}
              <div className="flex items-end gap-2">
                <textarea
                  aria-label="Sua pergunta"
                  value={texto}
                  onChange={(e) => setTexto(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
                      e.preventDefault()
                      enviar(texto)
                    }
                  }}
                  rows={2}
                  maxLength={1000}
                  placeholder="Escreva sua pergunta"
                  className="flex-1 resize-none rounded-lg border border-borda bg-superficie text-base sm:text-sm focus:ring-2 focus:ring-azul"
                />
                {respondendo ? (
                  <button
                    type="button"
                    onClick={interromper}
                    aria-label="Interromper resposta"
                    className="rounded-lg border border-borda p-3"
                  >
                    <Square className="w-5 h-5" aria-hidden="true" />
                  </button>
                ) : (
                  <button
                    type="submit"
                    aria-label="Enviar"
                    disabled={!texto.trim()}
                    className="rounded-lg bg-azul text-sobre-azul p-3 disabled:opacity-50"
                  >
                    <SendHorizontal className="w-5 h-5" aria-hidden="true" />
                  </button>
                )}
              </div>
              <p className="mt-2 text-xs text-texto-suave">
                Resposta gerada por inteligência artificial: confira no documento citado. Atendimento humano:{' '}
                <a className="underline" href="mailto:pesquisa@ufpi.edu.br">
                  pesquisa@ufpi.edu.br
                </a>
              </p>
            </div>
          </form>
        </main>
      </div>
    </div>
  )
}
