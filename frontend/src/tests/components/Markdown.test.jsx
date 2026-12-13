import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import Markdown from '../../components/chat/Markdown'
import { ligarCitacoes } from '../../utils/citacoes'

const FONTES = [{ n: 1, url: 'https://ufpi.br/e.pdf', pagina: 3 }, { n: 2, url: 'arquivo.pdf', pagina: 1 }]

describe('Markdown', () => {
  it('monta listas e tabelas e liga a citação à fonte', () => {
    render(<Markdown texto={'- um [1]\n- dois [1, 2]\n\n| A | B |\n|---|---|\n| x | y |'} fontes={FONTES} />)
    expect(screen.getAllByRole('listitem')).toHaveLength(2)
    expect(screen.getByRole('table')).toBeInTheDocument()
    const links = screen.getAllByRole('link', { name: '[1]' })
    expect(links).toHaveLength(2)
    expect(links[0]).toHaveAttribute('href', 'https://ufpi.br/e.pdf#page=3')
    expect(links[0]).toHaveAttribute('target', '_blank')
    expect(screen.queryByRole('link', { name: '[2]' })).not.toBeInTheDocument()
  })

  it('não interpreta HTML nem carrega imagem', () => {
    const { container } = render(<Markdown texto={'<img src=x onerror=alert(1)> ![a](https://x/y.png) [b](javascript:alert(1))'} />)
    expect(container.querySelector('img')).toBeNull()
    expect(container.querySelector('a').getAttribute('href')).not.toContain('javascript')
  })

  it('não mexe em citação dentro de código', () => {
    expect(ligarCitacoes('`v[1]` e [1]', FONTES)).toBe('`v[1]` e [\\[1\\]](<https://ufpi.br/e.pdf#page=3>)')
  })
})
