// Biblioteca e orientações do assistente (só administrador).
import api from './index'

const r = (res) => res.data
const DOCS = '/api/chatbot/documentos'

function formulario(campos) {
  const dados = new FormData()
  Object.entries(campos).forEach(([nome, valor]) => valor && dados.append(nome, valor))
  return dados
}

export const listarDocumentos = () => api.get(DOCS).then(r)
export const enviarDocumento = (campos) => api.post(DOCS, formulario(campos)).then(r)
export const alterarDocumento = (id, mudancas) => api.patch(`${DOCS}/${id}`, mudancas).then(r)
export const substituirArquivo = (id, arquivo) =>
  api.put(`${DOCS}/${id}/arquivo`, formulario({ arquivo })).then(r)
export const textoDocumento = (id) => api.get(`${DOCS}/${id}/texto`).then(r)
export const excluirDocumento = (id) => api.delete(`${DOCS}/${id}`)
export const lerOrientacoes = () => api.get('/api/chatbot/orientacoes').then(r)
export const salvarOrientacoes = (corpo) => api.put('/api/chatbot/orientacoes', corpo).then(r)

export const lerInterruptor = () => api.get('/api/chatbot/interruptor').then(r)
export const alterarInterruptor = (mudancas) => api.patch('/api/chatbot/interruptor', mudancas).then(r)

export const mensagemDeErro = (e) => {
  const detalhe = e.response?.data?.detail
  return typeof detalhe === 'string' ? detalhe : 'Não foi possível concluir. Confira os campos.'
}
