import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import Assistente from '../../pages/Assistente'
import * as chat from '../../api/chat'
import { reiniciar } from '../../stores/conversas'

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
    reiniciar()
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

  /** `perguntar` que fica em andamento até o teste mandar terminar. */
  function emEspera() {
    const controle = {}
    chat.perguntar.mockImplementation((id, texto, opcoes) => {
      controle.opcoes = opcoes
      return new Promise((resolve) => {
        controle.terminar = () => resolve(RESPOSTA)
      })
    })
    return controle
  }

  it('mostra a etapa e as fontes antes do texto', async () => {
    const geracao = emEspera()
    render(<Assistente />)
    escrever('Qual o prazo?')
    await waitFor(() => expect(geracao.opcoes).toBeDefined())
    act(() => {
      geracao.opcoes.aoFontes([{ ...RESPOSTA.fontes[0], citada: false }])
      geracao.opcoes.aoEtapa('fila')
    })
    expect(screen.getByText(/Na fila/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: '[1] Aditivo nº 3, p. 1' })).toBeInTheDocument()
    act(() => geracao.opcoes.aoPedaco('Até '))
    expect(await screen.findByText('Até')).toBeInTheDocument()
    await act(async () => geracao.terminar())
  })

  it('continua respondendo ao trocar de conversa e ao sair da página', async () => {
    const geracao = emEspera()
    const pagina = render(<Assistente />)
    escrever('Primeira pergunta')
    await waitFor(() => expect(geracao.opcoes).toBeDefined())
    expect(screen.queryByLabelText('Enviar')).not.toBeInTheDocument()

    fireEvent.click(screen.getByText('Nova conversa'))
    expect(screen.getByLabelText('Enviar')).toBeInTheDocument()
    expect(screen.getByText('Respondendo: Primeira pergunta')).toBeInTheDocument()
    pagina.unmount()
    expect(geracao.opcoes.signal.aborted).toBe(false)
    await act(async () => geracao.terminar())

    chat.lerSessao.mockResolvedValue({ mensagens: [{ id: 6, papel: 'usuario', texto: 'Primeira pergunta' }, RESPOSTA] })
    render(<Assistente />)
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Primeira pergunta' })))
    expect(screen.getByText('04/05/2026')).toBeInTheDocument()
  })

  it('interrompe no servidor e avisa antes de fechar a página', async () => {
    const geracao = emEspera()
    render(<Assistente />)
    escrever('Qual o prazo?')
    await waitFor(() => expect(geracao.opcoes).toBeDefined())
    const fechar = () => {
      const evento = new Event('beforeunload', { cancelable: true })
      window.dispatchEvent(evento)
      return evento.defaultPrevented
    }
    expect(fechar()).toBe(true)

    fireEvent.click(screen.getByLabelText('Interromper resposta'))
    expect(geracao.opcoes.signal.aborted).toBe(true)
    expect(fechar()).toBe(false)
    await act(async () => geracao.terminar())
    expect(screen.queryByText('04/05/2026')).not.toBeInTheDocument()
  })

  it('mostra o erro e devolve a pergunta ao campo', async () => {
    chat.perguntar.mockRejectedValue(new Error('O assistente está desligado.'))
    render(<Assistente />)
    escrever('Qual o prazo?')
    expect(await screen.findByRole('alert')).toHaveTextContent('desligado')
    expect(screen.getByLabelText('Sua pergunta')).toHaveValue('Qual o prazo?')
  })
})
