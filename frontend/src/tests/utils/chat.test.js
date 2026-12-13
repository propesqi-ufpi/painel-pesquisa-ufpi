import { afterEach, describe, expect, it, vi } from 'vitest'
import { perguntar } from '../../api/chat'

function fluxo(...partes) {
  const fila = partes.map((p) => new TextEncoder().encode(p))
  return {
    ok: true,
    body: { getReader: () => ({ read: async () => ({ done: !fila.length, value: fila.shift() }) }) },
  }
}

describe('perguntar', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('junta linhas partidas, ignora o keep-alive e devolve a mensagem final', async () => {
    vi.stubGlobal('fetch', vi.fn(async () =>
      fluxo(': vivo\n\ndata: {"type":"token","con', 'tent":"Até "}\n\n',
        'data: {"type":"message","content":{"id":1}}\n\ndata: [DONE]\n\n')))
    const pedacos = []
    await expect(perguntar('x', 'q', { aoPedaco: (p) => pedacos.push(p) })).resolves.toEqual({ id: 1 })
    expect(pedacos).toEqual(['Até '])
  })

  it('transforma o evento de erro em exceção', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => fluxo('data: {"type":"error","content":"falhou"}\n\n')))
    await expect(perguntar('x', 'q')).rejects.toThrow('falhou')
  })
})
