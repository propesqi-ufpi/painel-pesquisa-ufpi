import { StrictMode } from 'react'
import { render, screen, act } from '@testing-library/react'
import NumeroAnimado from '../../components/NumeroAnimado'

function comMovimento() {
  const original = window.matchMedia
  window.matchMedia = (query) => ({ matches: false, media: query, addEventListener() {}, removeEventListener() {} })
  return () => { window.matchMedia = original }
}

describe('NumeroAnimado (VIS-05)', () => {
  it('com "menos movimento", mostra o valor final na hora, com ponto de milhar', () => {
    render(<p><NumeroAnimado valor={1234} /></p>)
    expect(screen.getByText('1.234')).toBeInTheDocument()
  })

  it('texto já formatado passa direto, e vazio vira travessão', () => {
    const { rerender } = render(<p><NumeroAnimado valor="R$ 1,2 mi" /></p>)
    expect(screen.getByText('R$ 1,2 mi')).toBeInTheDocument()
    rerender(<p><NumeroAnimado valor={undefined} /></p>)
    expect(screen.getByText('—')).toBeInTheDocument()
  })

  describe('com movimento', () => {
    let restaurar
    beforeEach(() => {
      restaurar = comMovimento()
      vi.useFakeTimers({ toFake: ['requestAnimationFrame', 'cancelAnimationFrame', 'performance'] })
    })
    afterEach(() => {
      vi.useRealTimers()
      restaurar()
    })

    it('conta de 0 até o valor e para nele', () => {
      render(<p data-testid="v"><NumeroAnimado valor={1000} /></p>)
      expect(screen.getByTestId('v')).toHaveTextContent('0')
      act(() => vi.advanceTimersByTime(350))
      const meio = Number(screen.getByTestId('v').textContent.replace('.', ''))
      expect(meio).toBeGreaterThan(0)
      expect(meio).toBeLessThan(1000)
      act(() => vi.advanceTimersByTime(500))
      expect(screen.getByTestId('v')).toHaveTextContent('1.000')
    })

    it('sobrevive ao efeito montado duas vezes (StrictMode)', () => {
      render(<StrictMode><p data-testid="v"><NumeroAnimado valor={500} /></p></StrictMode>)
      act(() => vi.advanceTimersByTime(800))
      expect(screen.getByTestId('v')).toHaveTextContent('500')
    })

    it('ao mudar o valor (filtro), conta a partir do anterior', () => {
      const { rerender } = render(<p data-testid="v"><NumeroAnimado valor={100} /></p>)
      act(() => vi.advanceTimersByTime(800))
      rerender(<p data-testid="v"><NumeroAnimado valor={40} /></p>)
      act(() => vi.advanceTimersByTime(16))
      const logo = Number(screen.getByTestId('v').textContent)
      expect(logo).toBeLessThanOrEqual(100)
      expect(logo).toBeGreaterThan(40)
      act(() => vi.advanceTimersByTime(800))
      expect(screen.getByTestId('v')).toHaveTextContent('40')
    })
  })
})
