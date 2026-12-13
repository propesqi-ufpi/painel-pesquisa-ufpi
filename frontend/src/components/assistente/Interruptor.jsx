// Liga e desliga o assistente para o público (só administrador).
import { useEffect, useState } from 'react'
import * as api from '../../api/biblioteca'

const quando = (v) => new Date(`${v}Z`).toLocaleString('pt-BR')
const campo = 'w-full rounded-lg border border-borda bg-superficie text-sm focus:ring-2 focus:ring-azul'

export default function Interruptor() {
  const [dados, setDados] = useState(null)
  const [form, setForm] = useState({ mensagem: '', teto_diario: 0 })
  const [erro, setErro] = useState('')
  const [ocupado, setOcupado] = useState(false)

  const aplicar = (d) => {
    setDados(d)
    setForm({ mensagem: d.mensagem, teto_diario: d.teto_diario })
    setErro('')
  }

  useEffect(() => {
    api.lerInterruptor().then(aplicar).catch((e) => setErro(api.mensagemDeErro(e)))
  }, [])

  async function mudar(mudancas) {
    setOcupado(true)
    try {
      aplicar(await api.alterarInterruptor(mudancas))
    } catch (e) {
      setErro(api.mensagemDeErro(e))
    } finally {
      setOcupado(false)
    }
  }

  if (!dados) return erro ? <p role="alert" className="text-sm text-perigo">{erro}</p> : null

  const situacao = !dados.ligado ? 'Desligado' : dados.disponivel ? 'Ligado' : 'Parado pelo teto diário'
  return (
    <section aria-label="Situação do assistente" className="rounded-xl bg-superficie shadow-sm p-4 space-y-3">
      <div className="flex flex-wrap items-center gap-3">
        <p className="text-sm font-semibold">
          Assistente:{' '}
          <span className={dados.disponivel ? 'text-verde' : 'text-perigo'}>{situacao}</span>
        </p>
        <span className="text-xs text-texto-suave">
          {dados.perguntas_hoje} {dados.perguntas_hoje === 1 ? 'pergunta' : 'perguntas'} hoje
          {dados.atualizado_por && ` · mudado por ${dados.atualizado_por} em ${quando(dados.atualizado_em)}`}
        </span>
        <button
          type="button"
          disabled={ocupado}
          onClick={() => mudar({ ligado: !dados.ligado })}
          className="ml-auto rounded-lg bg-azul text-sobre-azul px-4 py-2 text-sm font-semibold disabled:opacity-60"
        >
          {dados.ligado ? 'Desligar' : 'Ligar'}
        </button>
      </div>
      {erro && <p role="alert" className="text-sm text-perigo">{erro}</p>}

      <details className="text-sm">
        <summary className="cursor-pointer font-medium">Mensagem, teto diário e histórico</summary>
        <form
          className="mt-3 space-y-3"
          onSubmit={(e) => {
            e.preventDefault()
            mudar({ mensagem: form.mensagem, teto_diario: Number(form.teto_diario) || 0 })
          }}
        >
          <label className="block">
            <span className="font-medium">Mensagem de indisponível</span>
            <textarea
              rows={3}
              maxLength={500}
              value={form.mensagem}
              onChange={(e) => setForm({ ...form, mensagem: e.target.value })}
              className={campo}
            />
          </label>
          <label className="block">
            <span className="font-medium">Teto diário de perguntas</span>
            <span className="block text-xs text-texto-suave">
              Ao atingir, o assistente para até o dia seguinte. Zero: sem teto.
            </span>
            <input
              type="number"
              min={0}
              max={100000}
              value={form.teto_diario}
              onChange={(e) => setForm({ ...form, teto_diario: e.target.value })}
              className={`${campo} max-w-40`}
            />
          </label>
          <button type="submit" disabled={ocupado} className="rounded-lg border border-borda px-4 py-2 font-semibold disabled:opacity-60">
            Salvar mensagem e teto
          </button>
        </form>
        {dados.historico.length > 0 && (
          <ul aria-label="Mudanças" className="mt-3 space-y-1 text-xs text-texto-suave">
            {dados.historico.map((v) => (
              <li key={v.id}>
                {quando(v.atualizado_em)} · {v.atualizado_por} · {v.ligado ? 'ligado' : 'desligado'}
                {v.teto_diario > 0 && ` · teto ${v.teto_diario}`}
              </li>
            ))}
          </ul>
        )}
      </details>
    </section>
  )
}
