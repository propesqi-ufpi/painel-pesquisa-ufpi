import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import AdminAssistente from '../../pages/AdminAssistente'
import * as api from '../../api/biblioteca'

vi.mock('../../api/biblioteca', () => ({
  listarDocumentos: vi.fn(),
  alterarDocumento: vi.fn(),
  textoDocumento: vi.fn(),
  lerOrientacoes: vi.fn(),
  salvarOrientacoes: vi.fn(),
  lerInterruptor: vi.fn(),
  alterarInterruptor: vi.fn(),
  mensagemDeErro: () => 'falhou',
}))

const DOC = {
  id: 3, titulo: 'Aditivo novo', tipo: 'aditivo', programa: 'pibic', data_publicacao: '2026-05-01',
  estado: 'indexado', trechos: 2, ativo: false,
}
const DESLIGADO = {
  ligado: false, disponivel: false, mensagem: 'Indisponível.', teto_diario: 0, perguntas_hoje: 1, historico: [],
}
const abrir = () => render(<MemoryRouter><AdminAssistente /></MemoryRouter>)

describe('AdminAssistente', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    api.listarDocumentos.mockResolvedValue([DOC])
    api.alterarDocumento.mockResolvedValue({})
    api.lerOrientacoes.mockResolvedValue({ instrucoes: 'Seja breve.', informacoes: '', historico: [] })
    api.salvarOrientacoes.mockResolvedValue({})
    api.lerInterruptor.mockResolvedValue(DESLIGADO)
    api.alterarInterruptor.mockResolvedValue({ ...DESLIGADO, ligado: true, disponivel: true })
  })

  it('mostra o texto extraído e ativa o documento', async () => {
    api.textoDocumento.mockResolvedValue([{ pagina: 1, texto: 'Prazo prorrogado' }])
    abrir()
    fireEvent.click(await screen.findByText('Ver texto'))
    expect(await screen.findByText('Prazo prorrogado')).toBeInTheDocument()
    fireEvent.click(screen.getByText('Ativar'))
    await waitFor(() => expect(api.alterarDocumento).toHaveBeenCalledWith(3, { ativo: true }))
  })

  it('edita e salva as orientações', async () => {
    abrir()
    fireEvent.click(screen.getByText('Orientações'))
    const campo = await screen.findByLabelText('Informações provisórias')
    fireEvent.change(campo, { target: { value: 'Atendimento às 8h.' } })
    fireEvent.click(screen.getByText('Salvar'))
    await waitFor(() =>
      expect(api.salvarOrientacoes).toHaveBeenCalledWith({
        instrucoes: 'Seja breve.',
        informacoes: 'Atendimento às 8h.',
      }))
  })

  it('liga o assistente e salva mensagem e teto', async () => {
    abrir()
    fireEvent.click(await screen.findByRole('button', { name: 'Ligar' }))
    await waitFor(() => expect(api.alterarInterruptor).toHaveBeenCalledWith({ ligado: true }))
    expect(await screen.findByRole('button', { name: 'Desligar' })).toBeInTheDocument()
    fireEvent.change(screen.getByLabelText(/Teto diário/), { target: { value: '200' } })
    fireEvent.click(screen.getByText('Salvar mensagem e teto'))
    await waitFor(() =>
      expect(api.alterarInterruptor).toHaveBeenCalledWith({ mensagem: 'Indisponível.', teto_diario: 200 }))
  })
})
