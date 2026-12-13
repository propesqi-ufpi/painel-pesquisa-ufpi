import { useEffect, useState } from 'react'
import * as api from '../../api/biblioteca'

const CAMPOS = [
  ['instrucoes', 'Orientações de resposta', 2000,
    'Formato, tom e cuidados. Ex.: "Para prazos, responda primeiro a data e depois o documento." Não substituem as regras fixas de citar a fonte e não inventar.'],
  ['informacoes', 'Informações provisórias', 8000,
    'Fatos ainda sem documento oficial. Um assunto por parágrafo, escrito por extenso (programa, ano, datas). São mostrados ao público como fonte e valem sobre os documentos quando divergirem.'],
]

export default function Orientacoes() {
  const [form, setForm] = useState(null)
  const [meta, setMeta] = useState({ historico: [] })
  const [aviso, setAviso] = useState({ erro: '', ok: '' })
  const [ocupado, setOcupado] = useState(false)

  const aplicar = (dados) => {
    setMeta(dados)
    setForm({ instrucoes: dados.instrucoes, informacoes: dados.informacoes })
  }

  useEffect(() => {
    api.lerOrientacoes().then(aplicar).catch((e) => setAviso({ erro: api.mensagemDeErro(e), ok: '' }))
  }, [])

  async function salvar(evento) {
    evento.preventDefault()
    setOcupado(true)
    setAviso({ erro: '', ok: '' })
    try {
      await api.salvarOrientacoes(form)
      aplicar(await api.lerOrientacoes())
      setAviso({ erro: '', ok: 'Salvo. Vale a partir da próxima pergunta.' })
    } catch (e) {
      setAviso({ erro: api.mensagemDeErro(e), ok: '' })
    } finally {
      setOcupado(false)
    }
  }

  if (!form) {
    return aviso.erro
      ? <p role="alert" className="text-sm text-perigo">{aviso.erro}</p>
      : <p className="text-sm text-texto-suave">Carregando…</p>
  }

  return (
    <form onSubmit={salvar} className="rounded-xl bg-superficie shadow-sm p-4 space-y-4">
      {CAMPOS.map(([nome, rotulo, limite, ajuda]) => (
        <div key={nome}>
          <label htmlFor={nome} className="text-sm font-semibold">{rotulo}</label>
          <p className="text-xs text-texto-suave mb-1">{ajuda}</p>
          <textarea
            id={nome}
            rows={nome === 'instrucoes' ? 6 : 10}
            maxLength={limite}
            value={form[nome]}
            onChange={(e) => setForm({ ...form, [nome]: e.target.value })}
            className="w-full rounded-lg border border-borda bg-superficie text-sm focus:ring-2 focus:ring-azul"
          />
          <p className="text-xs text-texto-suave text-right">{form[nome].length} / {limite}</p>
        </div>
      ))}

      <div className="flex flex-wrap items-center gap-3">
        <button type="submit" disabled={ocupado} className="rounded-lg bg-azul text-sobre-azul px-4 py-2 text-sm font-semibold disabled:opacity-60">
          Salvar
        </button>
        {meta.atualizado_por && (
          <span className="text-xs text-texto-suave">
            Última gravação por {meta.atualizado_por} em {new Date(`${meta.atualizado_em}Z`).toLocaleString('pt-BR')}
          </span>
        )}
      </div>
      {aviso.erro && <p role="alert" className="text-sm text-perigo">{aviso.erro}</p>}
      {aviso.ok && <p role="status" className="text-sm text-verde">{aviso.ok}</p>}

      {meta.historico.length > 0 && (
        <details className="text-sm">
          <summary className="cursor-pointer font-medium">Versões anteriores</summary>
          <ul className="mt-2 space-y-1">
            {meta.historico.map((v) => (
              <li key={v.id} className="flex items-center gap-3 text-xs">
                <span className="flex-1 min-w-0 truncate">
                  {new Date(`${v.atualizado_em}Z`).toLocaleString('pt-BR')} · {v.atualizado_por} · {v.instrucoes || v.informacoes || '(vazio)'}
                </span>
                <button
                  type="button"
                  className="rounded-md border border-borda px-2 py-1 hover:bg-azul-suave"
                  onClick={() => setForm({ instrucoes: v.instrucoes, informacoes: v.informacoes })}
                >
                  Carregar
                </button>
              </li>
            ))}
          </ul>
          <p className="mt-1 text-xs text-texto-suave">Carregar só preenche os campos; é preciso salvar.</p>
        </details>
      )}
    </form>
  )
}
