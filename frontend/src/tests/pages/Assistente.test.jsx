import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import Assistente from '../../pages/Assistente'
import * as chat from '../../api/chat'

vi.mock('../../api/chat', () => ({
  criarSessao: vi.fn(),
  lerSessao: vi.fn(),
  apagarSessao: vi.fn(),
  avaliar: vi.fn(),
  perguntar: vi.fn(),
}))
vi.mock('../../components/SeletorTema', () => ({ default: () => null }))

const RESPOSTA = {
  id: 7,
  papel: 'assistente',
  texto: 'Até **04/05/2026** [1].',
  fontes: [{ n: 1, documento: 'Aditivo nº 3', pagina: 1, url: 'https://ufpi.br/a.pdf', citada: true }],
}

function escrever(texto) {
  fireEvent.change(screen.getByLabelText('Sua pergunta'), { target: { value: texto } })
  fireEvent.click(screen.getByLabelText('Enviar'))
}

describe('Assistente', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.clear()
    chat.criarSessao.mockResolvedValue({ id: 'abc' })
    chat.perguntar.mockResolvedValue(RESPOSTA)
    chat.avaliar.mockResolvedValue()
  })

  it('pergunta, mostra a resposta com fonte e guarda a conversa', async () => {
    render(<Assistente />)
    escrever('Até quando vai o PIBITI?')
    const fonte = await screen.findByRole('link', { name: '[1] Aditivo nº 3, p. 1' })
    expect(fonte).toHaveAttribute('href', 'https://ufpi.br/a.pdf#page=1')
    expect(screen.getByText('04/05/2026').tagName).toBe('STRONG')
    expect(JSON.parse(localStorage.getItem('chat.conversas'))).toEqual([
      { id: 'abc', titulo: 'Até quando vai o PIBITI?' },
    ])
  })

  it('avalia a resposta', async () => {
    render(<Assistente />)
    escrever('Qual o prazo?')
    fireEvent.click(await screen.findByLabelText('Resposta útil'))
    await waitFor(() => expect(chat.avaliar).toHaveBeenCalledWith('abc', 7, 1))
  })

  it('mostra o erro e devolve a pergunta ao campo', async () => {
    chat.perguntar.mockRejectedValue(new Error('O assistente está desligado.'))
    render(<Assistente />)
    escrever('Qual o prazo?')
    expect(await screen.findByRole('alert')).toHaveTextContent('desligado')
    expect(screen.getByLabelText('Sua pergunta')).toHaveValue('Qual o prazo?')
  })
})
