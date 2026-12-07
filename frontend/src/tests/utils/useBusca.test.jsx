import { renderHook, waitFor, act } from '@testing-library/react'
import useBusca, { comoLista } from '../../utils/useBusca'

function adiada() {
  let resolver, rejeitar
  const promessa = new Promise((res, rej) => { resolver = res; rejeitar = rej })
  return { promessa, resolver, rejeitar }
}

describe('useBusca', () => {
  it('começa carregando com o valor inicial e entrega os dados', async () => {
    const { result } = renderHook(() => useBusca(() => Promise.resolve([1, 2]), 'k', []))
    expect(result.current).toEqual([[], true])
    await waitFor(() => expect(result.current).toEqual([[1, 2], false]))
  })

  it('refaz a busca quando a chave muda e volta a carregar', async () => {
    const buscar = vi.fn((chave) => Promise.resolve(`dados ${chave.v}`))
    const a = { v: 'a' }
    const b = { v: 'b' }
    const { result, rerender } = renderHook(({ chave }) => useBusca(() => buscar(chave), chave, null), {
      initialProps: { chave: a },
    })
    await waitFor(() => expect(result.current).toEqual(['dados a', false]))
    rerender({ chave: b })
    expect(result.current).toEqual(['dados a', true])
    await waitFor(() => expect(result.current).toEqual(['dados b', false]))
    expect(buscar).toHaveBeenCalledTimes(2)
  })

  it('não busca de novo se a chave é a mesma', async () => {
    const buscar = vi.fn(() => Promise.resolve('x'))
    const { result, rerender } = renderHook(() => useBusca(buscar, 'fixa', null))
    await waitFor(() => expect(result.current[1]).toBe(false))
    rerender()
    rerender()
    expect(buscar).toHaveBeenCalledTimes(1)
  })

  it('descarta a resposta atrasada de uma chave antiga', async () => {
    const lenta = adiada()
    const rapida = adiada()
    const respostas = { a: lenta.promessa, b: rapida.promessa }
    const { result, rerender } = renderHook(({ chave }) => useBusca(() => respostas[chave], chave, 'inicial'), {
      initialProps: { chave: 'a' },
    })
    rerender({ chave: 'b' })
    await act(async () => { rapida.resolver('resposta de b') })
    await act(async () => { lenta.resolver('resposta de a') })
    expect(result.current).toEqual(['resposta de b', false])
  })

  it('em erro, mantém os dados anteriores e para de carregar', async () => {
    const falha = adiada()
    const respostas = { a: Promise.resolve('bons'), b: falha.promessa }
    const { result, rerender } = renderHook(({ chave }) => useBusca(() => respostas[chave], chave, null), {
      initialProps: { chave: 'a' },
    })
    await waitFor(() => expect(result.current).toEqual(['bons', false]))
    rerender({ chave: 'b' })
    await act(async () => { falha.rejeitar(new Error('500')) })
    expect(result.current).toEqual(['bons', false])
  })

  it('comoLista aceita lista pura, { items } e vazio', () => {
    expect(comoLista([1])).toEqual([1])
    expect(comoLista({ items: [2] })).toEqual([2])
    expect(comoLista({})).toEqual([])
    expect(comoLista(null)).toEqual([])
  })
})
