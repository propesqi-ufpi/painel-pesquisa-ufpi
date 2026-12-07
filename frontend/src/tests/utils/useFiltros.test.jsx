import { renderHook, act } from '@testing-library/react'
import { MemoryRouter, useLocation, useNavigate } from 'react-router-dom'
import useFiltros from '../../utils/useFiltros'

const FILTROS = { centro: 'lista', ano: 'lista', inventor: 'texto' }

function montar(url = '/') {
  const wrapper = ({ children }) => <MemoryRouter initialEntries={[url]}>{children}</MemoryRouter>
  return renderHook(
    () => ({ filtros: useFiltros(FILTROS), local: useLocation() }),
    { wrapper },
  )
}

describe('useFiltros', () => {
  it('lê os filtros da URL, com chave repetida virando lista', () => {
    const { result } = montar('/?centro=CCN&centro=CCE&inventor=Silva')
    expect(result.current.filtros.campo('centro')[0]).toEqual(['CCN', 'CCE'])
    expect(result.current.filtros.campo('ano')[0]).toEqual([])
    expect(result.current.filtros.campo('inventor')[0]).toBe('Silva')
  })

  it('ativos omite os filtros vazios', () => {
    const { result } = montar('/?ano=2024')
    expect(result.current.filtros.ativos).toEqual({ centro: undefined, ano: ['2024'], inventor: undefined })
  })

  it('alterar escreve na URL e aceita função', () => {
    const { result } = montar('/')
    act(() => result.current.filtros.campo('centro')[1](['CCN']))
    act(() => result.current.filtros.campo('centro')[1]((atual) => [...atual, 'CCE']))
    expect(result.current.local.search).toBe('?centro=CCN&centro=CCE')
    act(() => result.current.filtros.campo('inventor')[1]('Ana'))
    expect(result.current.local.search).toBe('?centro=CCN&centro=CCE&inventor=Ana')
  })

  it('lista vazia e texto vazio somem da URL', () => {
    const { result } = montar('/?centro=CCN&inventor=Ana')
    act(() => result.current.filtros.campo('centro')[1]([]))
    act(() => result.current.filtros.campo('inventor')[1](''))
    expect(result.current.local.search).toBe('')
  })

  it('limpar tira só os filtros da página e preserva outros parâmetros', () => {
    const { result } = montar('/?aba=2&centro=CCN&ano=2024')
    act(() => result.current.filtros.limpar())
    expect(result.current.local.search).toBe('?aba=2')
  })

  it('ativos mantém a identidade enquanto o filtro não muda', () => {
    const { result, rerender } = montar('/?ano=2024')
    const antes = result.current.filtros.ativos
    rerender()
    expect(result.current.filtros.ativos).toBe(antes)
    act(() => result.current.filtros.campo('ano')[1](['2023']))
    expect(result.current.filtros.ativos).not.toBe(antes)
  })

  it('não empilha histórico: voltar sai da página, não desfaz filtro', () => {
    const wrapper = ({ children }) => (
      <MemoryRouter initialEntries={['/inicio', '/bolsistas']} initialIndex={1}>{children}</MemoryRouter>
    )
    const { result } = renderHook(
      () => ({ filtros: useFiltros(FILTROS), local: useLocation(), navegar: useNavigate() }),
      { wrapper },
    )
    act(() => result.current.filtros.campo('centro')[1](['CCN']))
    act(() => result.current.filtros.campo('centro')[1](['CCN', 'CCE']))
    act(() => result.current.navegar(-1))
    expect(result.current.local.pathname).toBe('/inicio')
  })
})
