import { render, screen } from '@testing-library/react'
import { MemoryRouter, Routes, Route } from 'react-router-dom'

vi.mock('../../components/Sidebar', () => ({ default: () => <nav>menu</nav> }))
vi.mock('../../components/Header', () => ({ default: () => <header>topo</header> }))

import Layout from '../../components/Layout'

describe('Layout', () => {
  it('oferece "Pular para o conteúdo" antes do menu, apontando para o main (VIS-08)', () => {
    render(
      <MemoryRouter>
        <Routes>
          <Route path="/" element={<Layout />}>
            <Route index element={<p>página</p>} />
          </Route>
        </Routes>
      </MemoryRouter>
    )
    const pular = screen.getByRole('link', { name: 'Pular para o conteúdo' })
    expect(pular).toHaveAttribute('href', '#conteudo')
    const main = screen.getByRole('main')
    expect(main).toHaveAttribute('id', 'conteudo')
    expect(main).toHaveAttribute('tabindex', '-1')
    // Vem antes do menu na ordem do documento, então é o primeiro Tab.
    expect(pular.compareDocumentPosition(screen.getByText('menu')) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    expect(main).toHaveTextContent('página')
  })
})
