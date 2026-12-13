// Conversa com o assistente. Usa fetch: a resposta chega em SSE por um POST,
// que o EventSource não faz e o axios não entrega aos poucos.
const BASE = '/api/chat'

async function chamar(caminho, opcoes) {
  const resposta = await fetch(`${BASE}${caminho}`, opcoes)
  if (!resposta.ok) {
    const corpo = await resposta.json().catch(() => ({}))
    const erro = new Error(typeof corpo.detail === 'string' ? corpo.detail : 'Falha na comunicação.')
    erro.status = resposta.status
    throw erro
  }
  return resposta
}

const json = (metodo, corpo) => ({
  method: metodo,
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(corpo),
})

export const situacao = () => chamar('/situacao').then((r) => r.json())
export const criarSessao = () => chamar('/sessoes', { method: 'POST' }).then((r) => r.json())
export const lerSessao = (id) => chamar(`/sessoes/${id}`).then((r) => r.json())
export const apagarSessao = (id) => chamar(`/sessoes/${id}`, { method: 'DELETE' })
export const renomearSessao = (id, titulo) =>
  chamar(`/sessoes/${id}`, json('PATCH', { titulo })).then((r) => r.json())
export const avaliar = (id, mensagem, nota) =>
  chamar(`/sessoes/${id}/mensagens/${mensagem}/avaliacao`, json('PUT', { nota }))

/**
 * Lê o fluxo, avisa o andamento e devolve a mensagem final.
 * Contrato dos eventos em backend/app/routers/chat.py; tipos desconhecidos são ignorados.
 */
export async function perguntar(id, texto, { aoPedaco, aoEtapa, aoFontes, signal } = {}) {
  const resposta = await chamar(`/sessoes/${id}/mensagens`, { ...json('POST', { texto }), signal })
  const leitor = resposta.body.getReader()
  const decodificador = new TextDecoder()
  let resto = ''
  let final = null
  for (;;) {
    const { done, value } = await leitor.read()
    if (done) break
    resto += decodificador.decode(value, { stream: true })
    const linhas = resto.split('\n')
    resto = linhas.pop() // a última linha pode estar pela metade
    for (const linha of linhas) {
      if (!linha.startsWith('data: ') || linha === 'data: [DONE]') continue
      const { type, content } = JSON.parse(linha.slice(6))
      if (type === 'token') aoPedaco?.(content)
      else if (type === 'stage') aoEtapa?.(content)
      else if (type === 'sources') aoFontes?.(content)
      else if (type === 'message') final = content
      else if (type === 'error') throw new Error(content)
    }
  }
  if (!final) throw new Error('A resposta foi interrompida. Tente novamente.')
  return final
}
