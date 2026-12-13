// Estado das conversas com o assistente, fora do ciclo de vida da página: trocar de
// conversa (ou de rota) não interrompe nem perde uma resposta em andamento.
import { useSyncExternalStore } from 'react'
import * as chat from '../api/chat'

const CHAVE = 'chat.conversas' // só neste navegador: [{ id, titulo }]
const VAZIA = {
  id: null, // id da sessão no servidor
  mensagens: [],
  rascunho: '',
  erro: '',
  parcial: null, // null: nada sendo respondido
  etapa: null,
  fontes: [],
}

const ouvintes = new Set()
const emAndamento = new Map() // chave → AbortController
let contador = 0
let estado = inicial()

function lerLista() {
  try {
    return JSON.parse(localStorage.getItem(CHAVE)) ?? []
  } catch {
    return []
  }
}

function inicial() {
  return { lista: lerLista(), atual: 'nova:0', conversas: {} }
}

function publicar(mudanca) {
  estado = { ...estado, ...mudanca }
  ouvintes.forEach((avisar) => avisar())
}

const ler = (chave) => estado.conversas[chave] ?? VAZIA

function mudar(chave, mudanca) {
  const antes = ler(chave)
  const depois = typeof mudanca === 'function' ? mudanca(antes) : mudanca
  publicar({ conversas: { ...estado.conversas, [chave]: { ...antes, ...depois } } })
}

function gravarLista(lista) {
  try {
    localStorage.setItem(CHAVE, JSON.stringify(lista))
  } catch {
    // Sem storage, o histórico vale só enquanto a página estiver aberta.
  }
  publicar({ lista })
}

export function useConversas() {
  const retrato = useSyncExternalStore(
    (avisar) => {
      ouvintes.add(avisar)
      return () => ouvintes.delete(avisar)
    },
    () => estado,
  )
  return { ...retrato, conversa: retrato.conversas[retrato.atual] ?? VAZIA }
}

export function nova() {
  publicar({ atual: `nova:${++contador}` })
}

export const abertaSemSessao = () => !ler(estado.atual).id

/** Endereço sem id: se a conversa aberta já é uma sessão, começa uma nova. */
export function sairDaSessao() {
  if (ler(estado.atual).id) nova()
}

export const escrever = (chave, rascunho) => mudar(chave, { rascunho })

/** Devolve false se a conversa não existe mais. */
export async function abrir(id) {
  // Já na tela (é o caso da conversa que acabou de ganhar endereço): não recarrega.
  const aberta = ler(estado.atual)
  if (aberta.id === id && aberta.mensagens.length) return true
  const chave = Object.keys(estado.conversas).find((c) => estado.conversas[c].id === id) ?? id
  publicar({ atual: chave })
  if (emAndamento.has(chave)) return true
  mudar(chave, { id, erro: '' })
  const antes = ler(chave).mensagens
  try {
    const { mensagens } = await chat.lerSessao(id)
    // Uma pergunta enviada enquanto o histórico chegava não pode ser apagada por ele.
    if (ler(chave).mensagens === antes) mudar(chave, { mensagens })
  } catch (e) {
    if (e.status === 404) {
      gravarLista(estado.lista.filter((x) => x.id !== id))
      const resto = { ...estado.conversas }
      delete resto[chave]
      publicar({ conversas: resto })
      if (estado.atual === chave) {
        nova()
        mudar(estado.atual, { erro: e.message })
      }
      return false
    }
    mudar(chave, { erro: e.message })
  }
  return true
}

export function interromper(chave) {
  emAndamento.get(chave)?.abort() // fechar a conexão cancela também no servidor
  emAndamento.delete(chave)
  if (estado.conversas[chave]) mudar(chave, { parcial: null, etapa: null, fontes: [] })
}

export async function apagar(id) {
  const chave = Object.keys(estado.conversas).find((c) => estado.conversas[c].id === id)
  if (chave) interromper(chave)
  try {
    await chat.apagarSessao(id)
  } catch (e) {
    if (e.status !== 404) return mudar(estado.atual, { erro: e.message })
  }
  gravarLista(estado.lista.filter((x) => x.id !== id))
  if (ler(estado.atual).id === id) nova()
}

function semResposta(mensagens, pergunta) {
  const ultima = mensagens.at(-1)
  return ultima?.papel === 'usuario' && ultima.texto === pergunta
}

/** A conversa com atividade mais recente vai para o topo da lista. */
function subir(id, pergunta) {
  const item = estado.lista.find((x) => x.id === id) ?? { id, titulo: pergunta.slice(0, 80) }
  gravarLista([item, ...estado.lista.filter((x) => x.id !== id)])
}

export async function enviar(pergunta) {
  const chave = estado.atual
  pergunta = pergunta.trim()
  if (!pergunta || emAndamento.has(chave)) return
  const meu = new AbortController()
  emAndamento.set(chave, meu)
  mudar(chave, (c) => ({
    erro: '',
    rascunho: '',
    parcial: '',
    etapa: null,
    fontes: [],
    // Nova tentativa da pergunta sem resposta: ela já está na tela.
    mensagens: semResposta(c.mensagens, pergunta)
      ? c.mensagens
      : [...c.mensagens, { papel: 'usuario', texto: pergunta }],
  }))
  // Interrompida ou apagada: nada do que ainda chegar vale.
  const vigente = () => emAndamento.get(chave) === meu

  // Os pedaços se acumulam e vão para a tela no máximo uma vez por quadro.
  let acumulado = ''
  let quadro = null
  const descarregar = () => {
    quadro = null
    if (vigente()) mudar(chave, { parcial: acumulado })
  }

  try {
    let { id } = ler(chave)
    if (!id) {
      id = (await chat.criarSessao()).id
      if (!vigente()) return void chat.apagarSessao(id).catch(() => {}) // não deixa sessão vazia
      mudar(chave, { id })
    }
    subir(id, pergunta)
    const final = await chat.perguntar(id, pergunta, {
      signal: meu.signal,
      aoEtapa: (etapa) => vigente() && mudar(chave, { etapa }),
      aoFontes: (fontes) => vigente() && mudar(chave, { fontes }),
      aoPedaco: (p) => {
        acumulado += p
        quadro ??= requestAnimationFrame(descarregar)
      },
    })
    if (vigente()) mudar(chave, (c) => ({ mensagens: [...c.mensagens, final] }))
  } catch (e) {
    if (vigente()) mudar(chave, (c) => ({ erro: e.message, rascunho: c.rascunho || pergunta }))
  } finally {
    if (quadro !== null) cancelAnimationFrame(quadro)
    if (vigente()) {
      emAndamento.delete(chave)
      mudar(chave, { parcial: null, etapa: null, fontes: [] })
    }
  }
}

export async function avaliar(mensagem, nota) {
  const chave = estado.atual
  try {
    await chat.avaliar(ler(chave).id, mensagem.id, nota)
    mudar(chave, (c) => ({
      mensagens: c.mensagens.map((x) => (x.id === mensagem.id ? { ...x, avaliacao: nota || null } : x)),
    }))
  } catch (e) {
    mudar(chave, { erro: e.message })
  }
}

export async function renomear(id, titulo) {
  titulo = titulo.trim().slice(0, 80)
  if (!titulo) return
  try {
    await chat.renomearSessao(id, titulo)
    gravarLista(estado.lista.map((x) => (x.id === id ? { ...x, titulo } : x)))
  } catch (e) {
    mudar(estado.atual, { erro: e.message })
  }
}

/** Só para os testes: volta ao estado de página recém-aberta. */
export function reiniciar() {
  emAndamento.forEach((c) => c.abort())
  emAndamento.clear()
  estado = inicial()
}

window.addEventListener('beforeunload', (e) => {
  if (!emAndamento.size) return
  e.preventDefault()
  e.returnValue = '' // navegadores mais antigos só avisam com isto
})
