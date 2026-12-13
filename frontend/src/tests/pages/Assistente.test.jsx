import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { useEffect } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom'
import Assistente from '../../pages/Assistente'
import * as chat from '../../api/chat'
import { reiniciar } from '../../stores/conversas'

vi.mock('../../api/chat', () => ({
  criarSessao: vi.fn(),
  lerSessao: vi.fn(),
  apagarSessao: vi.fn(),
  renomearSessao: vi.fn(),
  situacao: vi.fn(),
  avaliar: vi.fn(),
  perguntar: vi.fn(),
}))
vi.mock('../../components/SeletorTema', () => ({ default: () => null }))

let endereco
function Endereco() {
  const { pathname } = useLocation()
  useEffect(() => {
    endereco = pathname
  }, [pathname])
  return null
}

const abrirPagina = (caminho = '/assistente') =>
  render(
    <MemoryRouter initialEntries={[caminho]}>
      <Routes>
        <Route path="/assistente/:id?" element={<Assistente />} />
      </Routes>
      <Endereco />
    </MemoryRouter>,
  )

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
    chat.situacao.mockResolvedValue({ disponivel: true, mensagem: null })
    chat.apagarSessao.mockResolvedValue()
    chat.renomearSessao.mockResolvedValue({})
    chat.lerSessao.mockResolvedValue({ mensagens: [] })
  })

  it('pergunta, mostra a resposta com fonte e guarda a conversa', async () => {
    abrirPagina()
    escrever('Até quando vai o PIBITI?')
    const fonte = await screen.findByRole('link', { name: '[1] Aditivo nº 3, p. 1' })
    expect(fonte).toHaveAttribute('href', 'https://ufpi.br/a.pdf#page=1')
    expect(screen.getByText('04/05/2026').tagName).toBe('STRONG')
    expect(JSON.parse(localStorage.getItem('chat.conversas'))).toEqual([
      { id: 'abc', titulo: 'Até quando vai o PIBITI?' },
    ])
  })

  it('avalia a resposta', async () => {
    abrirPagina()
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
    abrirPagina()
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
    const pagina = abrirPagina()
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
    abrirPagina()
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Primeira pergunta' })))
    expect(screen.getByText('04/05/2026')).toBeInTheDocument()
  })

  it('interrompe no servidor e avisa antes de fechar a página', async () => {
    const geracao = emEspera()
    abrirPagina()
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
    abrirPagina()
    escrever('Qual o prazo?')
    expect(await screen.findByRole('alert')).toHaveTextContent('desligado')
    expect(screen.getByLabelText('Sua pergunta')).toHaveValue('Qual o prazo?')
  })

  const GUARDADAS = [
    { id: 'um', titulo: 'Primeira' },
    { id: 'dois', titulo: 'Segunda' },
  ]
  const guardar = () => {
    localStorage.setItem('chat.conversas', JSON.stringify(GUARDADAS))
    reiniciar()
  }
  const titulos = () => JSON.parse(localStorage.getItem('chat.conversas')).map((c) => c.titulo)

  it('dá endereço à conversa e a recupera ao recarregar', async () => {
    const pagina = abrirPagina()
    escrever('Qual o prazo?')
    await waitFor(() => expect(endereco).toBe('/assistente/abc'))
    await screen.findByText('04/05/2026')
    fireEvent.click(screen.getByText('Nova conversa'))
    expect(endereco).toBe('/assistente')
    expect(screen.queryByText('04/05/2026')).not.toBeInTheDocument()

    pagina.unmount()
    reiniciar()
    chat.lerSessao.mockResolvedValue({ mensagens: [{ id: 6, papel: 'usuario', texto: 'Qual o prazo?' }, RESPOSTA] })
    abrirPagina('/assistente/abc')
    expect(await screen.findByText('04/05/2026')).toBeInTheDocument()
    expect(chat.lerSessao).toHaveBeenCalledWith('abc')
  })

  it('volta ao início quando o endereço não existe', async () => {
    chat.lerSessao.mockRejectedValue(Object.assign(new Error('Conversa não encontrada'), { status: 404 }))
    abrirPagina('/assistente/sumiu')
    expect(await screen.findByRole('alert')).toHaveTextContent('não encontrada')
    await waitFor(() => expect(endereco).toBe('/assistente'))
  })

  it('leva ao topo a conversa com atividade', async () => {
    guardar()
    abrirPagina('/assistente/dois')
    await act(async () => {})
    escrever('Qual o prazo?')
    await screen.findByText('04/05/2026')
    expect(titulos()).toEqual(['Segunda', 'Primeira'])
    expect(chat.criarSessao).not.toHaveBeenCalled()
  })

  it('renomeia pelo menu', async () => {
    guardar()
    abrirPagina()
    fireEvent.click(screen.getByLabelText('Opções da conversa: Primeira'))
    fireEvent.click(screen.getByRole('button', { name: 'Renomear' }))
    const campo = screen.getByLabelText('Novo título')
    fireEvent.change(campo, { target: { value: 'Bolsas' } })
    await act(async () => fireEvent.submit(campo.closest('form')))
    expect(chat.renomearSessao).toHaveBeenCalledWith('um', 'Bolsas')
    expect(titulos()).toEqual(['Bolsas', 'Segunda'])
  })

  it('só apaga depois de confirmar', async () => {
    guardar()
    const confirmar = vi.spyOn(window, 'confirm').mockReturnValue(false)
    abrirPagina('/assistente/um')
    const apagar = () => {
      fireEvent.click(screen.getByLabelText('Opções da conversa: Primeira'))
      return act(async () => fireEvent.click(screen.getByRole('button', { name: 'Apagar' })))
    }
    await apagar()
    expect(chat.apagarSessao).not.toHaveBeenCalled()
    confirmar.mockReturnValue(true)
    await apagar()
    expect(chat.apagarSessao).toHaveBeenCalledWith('um')
    expect(titulos()).toEqual(['Segunda'])
    expect(endereco).toBe('/assistente')
    confirmar.mockRestore()
  })

  it('marca a pergunta sem resposta e tenta de novo sem duplicar', async () => {
    chat.lerSessao.mockResolvedValue({ mensagens: [{ id: 6, papel: 'usuario', texto: 'Qual o prazo?' }] })
    abrirPagina('/assistente/um')
    await act(async () => fireEvent.click(await screen.findByRole('button', { name: 'Tentar de novo' })))
    expect(chat.perguntar).toHaveBeenCalledWith('um', 'Qual o prazo?', expect.anything())
    expect(screen.getAllByText('Qual o prazo?', { selector: 'li' })).toHaveLength(1)
    expect(screen.queryByText(/sem resposta/)).not.toBeInTheDocument()
  })

  it('mostra a mensagem do administrador e não envia quando indisponível', async () => {
    chat.situacao.mockResolvedValue({ disponivel: false, mensagem: 'Voltamos na segunda.' })
    abrirPagina()
    expect(await screen.findByText('Voltamos na segunda.')).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText('Sua pergunta'), { target: { value: 'Qual o prazo?' } })
    expect(screen.getByLabelText('Enviar')).toBeDisabled()
    fireEvent.keyDown(screen.getByLabelText('Sua pergunta'), { key: 'Enter' })
    expect(chat.criarSessao).not.toHaveBeenCalled()
  })
})
