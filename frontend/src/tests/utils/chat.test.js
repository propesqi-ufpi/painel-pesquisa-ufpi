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

  it('avisa etapa e fontes e ignora tipos desconhecidos', async () => {
    vi.stubGlobal('fetch', vi.fn(async () =>
      fluxo('data: {"type":"stage","content":"fila"}\n\ndata: {"type":"novidade","content":1}\n\n',
        'data: {"type":"sources","content":[{"n":1}]}\n\ndata: {"type":"message","content":{"id":2}}\n\n')))
    const aoEtapa = vi.fn()
    const aoFontes = vi.fn()
    await expect(perguntar('x', 'q', { aoEtapa, aoFontes })).resolves.toEqual({ id: 2 })
    expect(aoEtapa).toHaveBeenCalledWith('fila')
    expect(aoFontes).toHaveBeenCalledWith([{ n: 1 }])
  })

  it('transforma o evento de erro em exceção', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => fluxo('data: {"type":"error","content":"falhou"}\n\n')))
    await expect(perguntar('x', 'q')).rejects.toThrow('falhou')
  })
})
