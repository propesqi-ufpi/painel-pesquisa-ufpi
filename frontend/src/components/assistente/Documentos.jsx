import { useCallback, useEffect, useState } from 'react'
import * as api from '../../api/biblioteca'

const TIPOS = { edital: 'Edital', aditivo: 'Aditivo', resolucao: 'Resolução', outro: 'Outro' }
const PROGRAMAS = { '': 'Todos / não se aplica', pibic: 'PIBIC', pibiti: 'PIBITI', 'pibic-em': 'PIBIC-EM' }
const ESTADOS = { indexado: 'Indexado', sem_texto: 'Sem texto (escaneado)', erro: 'Erro na leitura', pendente: 'Pendente' }
const VAZIO = { titulo: '', tipo: 'edital', programa: '', data_publicacao: '', url_oficial: '' }

const campo = 'w-full rounded-lg border border-borda bg-superficie text-sm focus:ring-2 focus:ring-azul'
const botao = 'rounded-md border border-borda px-2.5 py-1.5 text-xs hover:bg-azul-suave disabled:opacity-50'

export default function Documentos() {
  const [docs, setDocs] = useState(null)
  const [form, setForm] = useState(VAZIO)
  const [arquivo, setArquivo] = useState(null)
  const [editando, setEditando] = useState(null) // id do documento em edição
  const [previa, setPrevia] = useState(null) // { doc, trechos }
  const [aviso, setAviso] = useState({ erro: '', ok: '' })
  const [ocupado, setOcupado] = useState(false)

  const carregar = useCallback(
    () =>
      api
        .listarDocumentos()
        .then(setDocs)
        .catch((e) => setAviso({ erro: api.mensagemDeErro(e), ok: '' })),
    []
  )
  useEffect(() => {
    carregar()
  }, [carregar])

  async function executar(acao, ok) {
    setOcupado(true)
    setAviso({ erro: '', ok: '' })
    try {
      await acao()
      await carregar()
      setAviso({ erro: '', ok })
      return true
    } catch (e) {
      setAviso({ erro: api.mensagemDeErro(e), ok: '' })
      return false
    } finally {
      setOcupado(false)
    }
  }

  function limpar() {
    setForm(VAZIO)
    setArquivo(null)
    setEditando(null)
  }

  async function salvar(evento) {
    evento.preventDefault()
    const formulario = evento.target
    const feito = await executar(
      () =>
        editando
          ? api.alterarDocumento(editando, {
              ...form,
              programa: form.programa || null,
              data_publicacao: form.data_publicacao || null,
              url_oficial: form.url_oficial || null,
            })
          : api.enviarDocumento({ ...form, arquivo }),
      editando ? 'Dados salvos.' : 'Documento enviado. Confira o texto e ative para o assistente usar.'
    )
    if (feito) {
      limpar()
      formulario.reset()
    }
  }

  function editar(doc) {
    setEditando(doc.id)
    setForm({
      titulo: doc.titulo,
      tipo: doc.tipo,
      programa: doc.programa ?? '',
      data_publicacao: doc.data_publicacao ?? '',
      url_oficial: doc.url_oficial ?? '',
    })
  }

  const mudar = (nome) => (e) => setForm({ ...form, [nome]: e.target.value })

  return (
    <div className="space-y-4">
      <form onSubmit={salvar} className="rounded-xl bg-superficie shadow-sm p-4 grid gap-3 sm:grid-cols-2">
        <h2 className="sm:col-span-2 font-semibold text-sm">
          {editando ? 'Editar dados do documento' : 'Enviar documento'}
        </h2>
        <label className="text-xs sm:col-span-2">
          Título
          <input className={campo} value={form.titulo} onChange={mudar('titulo')} required minLength={3} maxLength={300} />
        </label>
        <label className="text-xs">
          Tipo
          <select className={campo} value={form.tipo} onChange={mudar('tipo')}>
            {Object.entries(TIPOS).map(([v, n]) => <option key={v} value={v}>{n}</option>)}
          </select>
        </label>
        <label className="text-xs">
          Programa
          <select className={campo} value={form.programa} onChange={mudar('programa')}>
            {Object.entries(PROGRAMAS).map(([v, n]) => <option key={v} value={v}>{n}</option>)}
          </select>
        </label>
        <label className="text-xs">
          Data de publicação
          <input type="date" className={campo} value={form.data_publicacao} onChange={mudar('data_publicacao')} />
        </label>
        <label className="text-xs">
          Link oficial
          <input type="url" className={campo} value={form.url_oficial} onChange={mudar('url_oficial')} placeholder="https://" />
        </label>
        {!editando && (
          <label className="text-xs sm:col-span-2">
            Arquivo PDF (até 15 MB)
            <input type="file" accept="application/pdf" required className="block mt-1 text-sm" onChange={(e) => setArquivo(e.target.files[0])} />
          </label>
        )}
        <div className="sm:col-span-2 flex gap-2">
          <button type="submit" disabled={ocupado} className="rounded-lg bg-azul text-sobre-azul px-4 py-2 text-sm font-semibold disabled:opacity-60">
            {editando ? 'Salvar dados' : 'Enviar'}
          </button>
          {editando && <button type="button" onClick={limpar} className={botao}>Cancelar</button>}
        </div>
      </form>

      {aviso.erro && <p role="alert" className="text-sm text-perigo">{aviso.erro}</p>}
      {aviso.ok && <p role="status" className="text-sm text-verde">{aviso.ok}</p>}

      {docs === null ? (
        <p className="text-sm text-texto-suave">Carregando…</p>
      ) : (
        <ul className="space-y-2">
          {docs.map((d) => (
            <li key={d.id} className="rounded-xl bg-superficie shadow-sm p-3 text-sm">
              <div className="flex flex-wrap items-start gap-x-3 gap-y-1">
                <p className="flex-1 min-w-[14rem] font-medium">{d.titulo}</p>
                <span className={`rounded-full px-2 py-0.5 text-xs ${d.ativo ? 'bg-azul-suave text-azul' : 'border border-borda text-texto-suave'}`}>
                  {d.ativo ? 'Ativo' : 'Desativado'}
                </span>
              </div>
              <p className="text-xs text-texto-suave">
                {TIPOS[d.tipo]} · {PROGRAMAS[d.programa ?? '']} · {d.data_publicacao ?? 'sem data'} ·{' '}
                <span className={d.estado === 'indexado' ? '' : 'text-perigo'}>{ESTADOS[d.estado]}</span> · {d.trechos} trechos
              </p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                <button type="button" className={botao} disabled={ocupado} onClick={() => executar(() => api.alterarDocumento(d.id, { ativo: !d.ativo }), d.ativo ? 'Documento desativado.' : 'Documento ativado.')}>
                  {d.ativo ? 'Desativar' : 'Ativar'}
                </button>
                <button type="button" className={botao} onClick={() => executar(async () => setPrevia({ doc: d, trechos: await api.textoDocumento(d.id) }), '')}>
                  Ver texto
                </button>
                <button type="button" className={botao} onClick={() => editar(d)}>Editar dados</button>
                <label className={`${botao} cursor-pointer`}>
                  Substituir PDF
                  <input
                    type="file"
                    accept="application/pdf"
                    className="sr-only"
                    onChange={(e) => {
                      const novo = e.target.files[0]
                      e.target.value = ''
                      if (novo && window.confirm(`Substituir o arquivo de "${d.titulo}"? O atual será apagado.`)) {
                        executar(() => api.substituirArquivo(d.id, novo), 'Arquivo substituído. Confira o texto e o link oficial.')
                      }
                    }}
                  />
                </label>
                <button
                  type="button"
                  className={`${botao} text-perigo`}
                  onClick={() => window.confirm(`Excluir "${d.titulo}" e o arquivo?`) && executar(() => api.excluirDocumento(d.id), 'Documento excluído.')}
                >
                  Excluir
                </button>
              </div>
              {previa?.doc.id === d.id && (
                <div className="mt-2 border-t border-borda pt-2">
                  <button type="button" className={botao} onClick={() => setPrevia(null)}>Fechar texto</button>
                  <div className="mt-2 max-h-72 overflow-y-auto space-y-2 text-xs whitespace-pre-wrap">
                    {previa.trechos.length === 0 && <p>Nenhum texto foi extraído deste PDF.</p>}
                    {previa.trechos.map((t, i) => (
                      <p key={i}><strong>p. {t.pagina}</strong> {t.texto}</p>
                    ))}
                  </div>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
