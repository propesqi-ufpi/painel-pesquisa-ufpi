import { useEffect, useMemo, useRef, useState } from 'react'
import { ArrowDown, ArrowUp, ArrowUpDown } from 'lucide-react'
import SkeletonTabela from './SkeletonTabela'
import { valorExibicao, VAZIO } from '../utils/exibicao'
import { ordenarLinhas, proximaOrdem } from '../utils/ordenacao'
import { formatarNumero } from '../utils/numeros'

const ARIA_SORT = { asc: 'ascending', desc: 'descending' }
const PROXIMA_ACAO = { asc: 'decrescente', desc: 'sem ordenação' }

function IconeOrdem({ dir }) {
  const Icone = dir === 'asc' ? ArrowUp : dir === 'desc' ? ArrowDown : ArrowUpDown
  return <Icone className="w-3 h-3 flex-shrink-0" strokeWidth={2.5} aria-hidden="true" />
}

function Cabecalho({ coluna, ordem, onOrdenar }) {
  const ativa = ordem?.key === coluna.key ? ordem.dir : null
  if (coluna.ordenavel === false) {
    return <th scope="col" className="text-xs font-semibold py-2 px-3 whitespace-nowrap">{coluna.label}</th>
  }

  return (
    <th scope="col" aria-sort={ARIA_SORT[ativa] ?? 'none'} className="text-xs whitespace-nowrap p-0">
      <button
        type="button"
        onClick={() => onOrdenar(coluna.key)}
        title={`Ordenar: ${ativa ? PROXIMA_ACAO[ativa] : 'crescente'}`}
        className="group w-full flex items-center gap-1 py-2 px-3 text-left font-semibold focus:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-white/70"
      >
        <span>{coluna.label}</span>
        <span className={`transition-opacity ${ativa ? 'opacity-100' : 'opacity-0 group-hover:opacity-70 group-focus-visible:opacity-70'}`}>
          <IconeOrdem dir={ativa} />
        </span>
      </button>
    </th>
  )
}

// Acima disso o texto de uma coluna `longo` fica cortado em três linhas.
const LIMITE_TEXTO_LONGO = 110

/*
 * Largura e quebra por tipo de coluna:
 *   longo: true   → largura mínima confortável; corta em 3 linhas, e o clique
 *                   (ou Enter) abre o texto inteiro; o hover mostra o texto todo.
 *   curta: true   → não quebra linha (códigos, anos, siglas).
 *   tipo 'pessoas' → largura mínima para os nomes não virarem uma coluna fina.
 */
function classesDaColuna(coluna) {
  if (coluna.longo) return 'min-w-[16rem] max-w-[32rem]'
  if (coluna.curta) return 'whitespace-nowrap'
  if (coluna.tipo === 'pessoas') return 'min-w-[10rem]'
  return ''
}

// `relative` prende o texto sr-only (absoluto) ao botão: sem isso ele escapa da
// rolagem da tabela e alarga a página no celular.
function TextoLongo({ texto, aberto, onAlternar }) {
  return (
    <button
      type="button"
      onClick={onAlternar}
      aria-expanded={aberto}
      title={aberto ? undefined : texto}
      className="relative block w-full text-left rounded hover:text-azul focus:outline-none focus-visible:ring-2 focus-visible:ring-azul"
    >
      <span className={aberto ? '' : 'line-clamp-3'}>{texto}</span>
      <span className="sr-only">{aberto ? ' (recolher)' : ' (ver texto completo)'}</span>
    </button>
  )
}

function Celula({ coluna, linha, aberta, onAlternar }) {
  const valor = valorExibicao(coluna, linha)
  const bruto = linha[coluna.key]
  // Quando a limpeza muda o texto, o valor original da planilha fica no tooltip.
  const original = bruto != null && String(bruto).trim() !== String(valor ?? '') ? String(bruto) : undefined
  const longo = coluna.longo && !coluna.render && typeof valor === 'string' && valor.length > LIMITE_TEXTO_LONGO

  let conteudo
  if (coluna.render) conteudo = coluna.render(valor, linha)
  else if (longo) conteudo = <TextoLongo texto={valor} aberto={aberta} onAlternar={onAlternar} />
  else conteudo = valor ?? <span className="text-texto-suave" aria-label="Não informado">{VAZIO}</span>

  return (
    <td title={longo ? undefined : original} className={`text-xs py-1.5 px-3 align-top ${classesDaColuna(coluna)}`}>
      {conteudo}
    </td>
  )
}

// Tabelas longas (TAB-05): desenha as linhas em lotes. O PD&I tem mais de
// 5 mil linhas, e desenhar todas de uma vez levava segundos. Ordenação e CSV
// continuam sobre a lista inteira; só o que vai para o DOM é recortado.
export const LOTE = 100

export default function TabelaPaginada({
  colunas = [],
  dados = [],
  loading = false,
  emptyMessage = 'Nenhum registro encontrado',
  pagina,
  totalPaginas,
  onAnterior,
  onProxima,
  ordemInicial = null,
}) {
  // `ordemInicial` (ex.: { key: 'nome', dir: 'asc' }) é só o ponto de partida:
  // o clique no cabeçalho segue o ciclo normal a partir dela.
  const [ordem, setOrdem] = useState(ordemInicial)
  // Linhas com o texto longo aberto, pela chave da linha.
  const [abertas, setAbertas] = useState(() => new Set())
  const alternarLinha = (chave) => setAbertas((atual) => {
    const nova = new Set(atual)
    if (nova.has(chave)) nova.delete(chave)
    else nova.add(chave)
    return nova
  })
  const linhas = useMemo(() => ordenarLinhas(dados, colunas, ordem), [dados, colunas, ordem])
  // Chave estável da linha: o id, ou a posição original (não a posição na tela).
  const posicao = useMemo(() => new Map(dados.map((linha, i) => [linha, i])), [dados])

  // Quantas linhas mostrar. Volta ao primeiro lote quando a lista muda
  // (novo filtro ou nova ordem), sem setState em efeito: a contagem guarda a
  // lista a que se refere e só vale para ela.
  const [mostrar, setMostrar] = useState({ base: null, n: LOTE })
  const quantas = mostrar.base === linhas ? mostrar.n : LOTE
  const visiveis = linhas.length > quantas ? linhas.slice(0, quantas) : linhas
  const faltam = linhas.length - visiveis.length
  const mostrarMais = () => setMostrar({ base: linhas, n: quantas + LOTE })

  // Nova ordem ou novo filtro: volta ao topo da tabela, onde está o lote novo.
  const rolagem = useRef(null)
  useEffect(() => {
    if (rolagem.current) rolagem.current.scrollTop = 0
  }, [linhas])

  // Rolou perto do fim? Carrega o próximo lote.
  const sentinela = useRef(null)
  useEffect(() => {
    const alvo = sentinela.current
    if (!alvo || typeof IntersectionObserver === 'undefined') return undefined
    const observador = new IntersectionObserver(
      (entradas) => {
        if (entradas.some((e) => e.isIntersecting)) {
          setMostrar((atual) => ({
            base: linhas,
            n: (atual.base === linhas ? atual.n : LOTE) + LOTE,
          }))
        }
      },
      { root: rolagem.current, rootMargin: '400px 0px' },
    )
    observador.observe(alvo)
    return () => observador.disconnect()
  }, [linhas, quantas])

  if (loading) return <SkeletonTabela />

  const comPaginacao = totalPaginas != null && totalPaginas > 0

  return (
    <div className="h-full min-h-0 flex flex-col">
      <div ref={rolagem} className="flex-1 overflow-y-auto overflow-x-auto">
        <table className="w-full text-left border-collapse font-condensed tabular-nums">
          <thead className="sticky top-0 z-10">
            <tr className="bg-faixa text-white">
              {colunas.map((col) => (
                <Cabecalho
                  key={col.key}
                  coluna={col}
                  ordem={ordem}
                  onOrdenar={(key) => setOrdem((atual) => proximaOrdem(atual, key))}
                />
              ))}
            </tr>
          </thead>
          <tbody>
            {dados.length === 0 ? (
              <tr>
                <td colSpan={colunas.length} className="text-center py-6 text-texto-suave text-xs">
                  {emptyMessage}
                </td>
              </tr>
            ) : (
              visiveis.map((linha, i) => {
                const chave = linha.id ?? posicao.get(linha)
                return (
                  <tr
                    key={chave}
                    className={`${
                      i % 2 === 0 ? 'bg-superficie' : 'bg-superficie-2'
                    } hover:bg-azul-suave transition-colors`}
                  >
                    {colunas.map((col) => (
                      <Celula key={col.key} coluna={col} linha={linha} aberta={abertas.has(chave)} onAlternar={() => alternarLinha(chave)} />
                    ))}
                  </tr>
                )
              })
            )}
          </tbody>
        </table>
        {faltam > 0 && (
          <div ref={sentinela} className="flex items-center justify-center gap-3 py-3 text-xs text-texto-suave">
            <span>
              Mostrando {formatarNumero(visiveis.length)} de {formatarNumero(linhas.length)}
            </span>
            <button
              type="button"
              onClick={mostrarMais}
              className="px-3 py-1 border border-borda rounded text-texto hover:bg-azul-suave focus:outline-none focus-visible:ring-2 focus-visible:ring-azul"
            >
              Mostrar mais {formatarNumero(Math.min(LOTE, faltam))}
            </button>
          </div>
        )}
      </div>

      {comPaginacao && (
        <div className="flex-shrink-0 flex items-center justify-between pt-2 border-t border-borda">
          <button
            onClick={onAnterior}
            disabled={pagina <= 1}
            className="px-3 py-1 text-xs border border-borda rounded hover:bg-azul-suave disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          >
            Anterior
          </button>
          <span className="text-xs text-texto-suave">
            Página {pagina} de {totalPaginas}
          </span>
          <button
            onClick={onProxima}
            disabled={pagina >= totalPaginas}
            className="px-3 py-1 text-xs border border-borda rounded hover:bg-azul-suave disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          >
            Próxima
          </button>
        </div>
      )}
    </div>
  )
}
