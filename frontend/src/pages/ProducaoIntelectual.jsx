import { useRef } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from 'recharts'
import {
  getKPIsProducao, getTiposProducao, getAnosProducao,
  getProducaoAnual, getVitrine,
} from '../api/index.js'
import CardMetrica from '../components/CardMetrica'
import SkeletonCard from '../components/SkeletonCard'
import ChipsFiltros from '../components/ChipsFiltros'
import FiltroSelect from '../components/FiltroSelect'
import FiltroTexto from '../components/FiltroTexto'
import BotaoLimparFiltros from '../components/BotaoLimparFiltros'
import TabelaPaginada from '../components/TabelaPaginada'
import { alternarValor } from '../utils/filtroCruzado'
import { barraClicavel } from '../components/graficos/barraClicavel'
import DicaFiltro from '../components/graficos/DicaFiltro'
import { useCoresGrafico } from '../utils/coresGrafico'
import TooltipGrafico from '../components/TooltipGrafico'
import BotaoExportarCSV from '../components/BotaoExportarCSV'
import BotaoExportarPNG from '../components/BotaoExportarPNG'
import { iconPatentes, iconSoftwares, iconMarcas } from '../assets/icons.js'
import useFiltros from '../utils/useFiltros'
import useBusca, { comoLista } from '../utils/useBusca'

const COLUNAS_VITRINE = [
  { key: 'pedido',     label: 'PEDIDO', curta: true },
  { key: 'ano',        label: 'ANO', curta: true },
  { key: 'titulo',     label: 'TÍTULO', longo: true },
  { key: 'inventores', label: 'INVENTORES', tipo: 'pessoas' },
  { key: 'descricao',  label: 'DESCRIÇÃO', longo: true },
]

// Parâmetros da API guardados na URL (TAB-04).
const FILTROS = {
  inventor: 'texto',
  ano:      'lista',
  tipo:     'lista',
}

export default function ProducaoIntelectual() {
  const cores = useCoresGrafico()

  const { campo, ativos: filtrosAtivos, limpar: limparFiltros } = useFiltros(FILTROS)
  const [filtroInventor, setFiltroInventor] = campo('inventor')
  const [filtroAno,      setFiltroAno]      = campo('ano')
  const [filtroTipo,     setFiltroTipo]     = campo('tipo')

  const refGraficoPatentes  = useRef(null)
  const refGraficoSoftwares = useRef(null)

  const [kpis, loadingKpis] = useBusca(getKPIsProducao, 'kpis', {})
  const [tiposDisponiveis] = useBusca(
    () => getTiposProducao().then((data) => data.map((t) => ({ value: t, label: t }))), 'tipos', [])
  const [anosDisponiveis] = useBusca(
    () => getAnosProducao().then((data) => data.map((a) => ({ value: String(a), label: String(a) }))), 'anos', [])
  // Os gráficos por ano ignoram o filtro de ano: mostram todos os anos e destacam os selecionados.
  const [graficos, loadingGraficos] = useBusca(
    () => Promise.all([
      getProducaoAnual({ tipo: 'PATENTE' }),
      getProducaoAnual({ tipo: 'SOFTWARE' }),
    ]).then(([patentes, softwares]) => ({ patentes, softwares })),
    'graficos', { patentes: [], softwares: [] })
  const dadosPatentes = graficos.patentes
  const dadosSoftwares = graficos.softwares
  const [vitrine, loadingVitrine] = useBusca(
    () => getVitrine({ ...filtrosAtivos, limit: 9999 }).then(comoLista), filtrosAtivos, [])

  const alternarAno = (v) => setFiltroAno((atual) => alternarValor(atual, v))

  // Mesmos campos nos seletores e nos chips de filtros ativos.
  const campos = [
    { rotulo: 'Inventores', valor: filtroInventor, alterar: setFiltroInventor, tipo: 'texto' },
    { rotulo: 'Ano', valor: filtroAno, alterar: setFiltroAno, opcoes: anosDisponiveis },
    { rotulo: 'Tipo', valor: filtroTipo, alterar: setFiltroTipo, opcoes: tiposDisponiveis },
  ]

  return (
    <div className="flex flex-col gap-3 lg:flex-row lg:items-start">

      {/* ── Filtros (sidebar esquerda) ── */}
      <div className="bg-superficie rounded-xl p-3 shadow-sm grid grid-cols-2 sm:grid-cols-4 gap-3 lg:w-40 lg:flex-shrink-0 lg:flex lg:flex-col lg:sticky lg:top-0">
        <FiltroTexto label="Inventores" value={filtroInventor} onChange={setFiltroInventor} placeholder="Buscar inventor…" />
        <FiltroSelect label="Ano"  value={filtroAno}  onChange={setFiltroAno}  options={anosDisponiveis} />
        <FiltroSelect label="Tipo" value={filtroTipo} onChange={setFiltroTipo} options={tiposDisponiveis} />
        <BotaoLimparFiltros onClick={limparFiltros} />
      </div>

      {/* ── Conteúdo principal ── */}
      <div className="flex-1 min-w-0 flex flex-col gap-3">

        <ChipsFiltros campos={campos} onLimpar={limparFiltros} />

        {/* Cards KPI */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 lg:flex-shrink-0">
          {loadingKpis ? (
            Array.from({ length: 4 }).map((_, i) => <SkeletonCard key={i} />)
          ) : (
            <>
              <CardMetrica titulo="Patentes"           valor={kpis['PATENTE']}           icone={iconPatentes} />
              <CardMetrica titulo="Softwares"          valor={kpis['SOFTWARE']}           icone={iconSoftwares} />
              <CardMetrica titulo="Marcas"             valor={kpis['MARCA']}              icone={iconMarcas} />
              <CardMetrica titulo="Desenho Industrial" valor={kpis['DESENHO INDUSTRIAL']} />
            </>
          )}
        </div>

        {/* Gráficos */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 lg:flex-shrink-0">

          <div className="bg-superficie rounded-xl p-3 shadow-sm">
            <div ref={refGraficoPatentes}>
              <h2 className="text-xs font-semibold text-center text-texto mb-2">
                Patentes depositadas x Ano
              </h2>
              <DicaFiltro />
              {loadingGraficos ? (
                <div className="h-36 flex items-center justify-center text-texto-suave text-xs">Carregando…</div>
              ) : (
                <ResponsiveContainer width="100%" height={170}>
                  <BarChart data={dadosPatentes.slice().reverse()} layout="vertical" margin={{ top: 0, right: 16, left: 0, bottom: 0 }}>
                    <CartesianGrid stroke={cores.grade} strokeDasharray="3 3" />
                    <XAxis stroke={cores.grade} type="number" tick={{ fontSize: 10, fill: cores.eixo }} />
                    <YAxis stroke={cores.grade} type="category" dataKey="ano" width={44} tick={{ fontSize: 10, fill: cores.eixo }} />
                    <Tooltip cursor={{ fill: cores.grade, fillOpacity: 0.6 }} content={<TooltipGrafico />} />
                    <Bar dataKey="depositadas" name="Depositadas" fill={cores.serie1} radius={[0, 3, 3, 0]} shape={barraClicavel({ categoria: 'ano', selecionados: filtroAno, onAlternar: alternarAno })} />
                  </BarChart>
                </ResponsiveContainer>
              )}
            </div>
            <div className="flex justify-end mt-1">
              <BotaoExportarPNG refGrafico={refGraficoPatentes} nomeArquivo="patentes_por_ano" />
            </div>
          </div>

          <div className="bg-superficie rounded-xl p-3 shadow-sm">
            <div ref={refGraficoSoftwares}>
              <h2 className="text-xs font-semibold text-center text-texto mb-2">
                Softwares Registrados x Ano
              </h2>
              <DicaFiltro />
              {loadingGraficos ? (
                <div className="h-36 flex items-center justify-center text-texto-suave text-xs">Carregando…</div>
              ) : (
                <ResponsiveContainer width="100%" height={170}>
                  <BarChart data={dadosSoftwares.slice().reverse()} layout="vertical" margin={{ top: 0, right: 16, left: 0, bottom: 0 }}>
                    <CartesianGrid stroke={cores.grade} strokeDasharray="3 3" />
                    <XAxis stroke={cores.grade} type="number" tick={{ fontSize: 10, fill: cores.eixo }} />
                    <YAxis stroke={cores.grade} type="category" dataKey="ano" width={44} tick={{ fontSize: 10, fill: cores.eixo }} />
                    <Tooltip cursor={{ fill: cores.grade, fillOpacity: 0.6 }} content={<TooltipGrafico />} />
                    <Bar dataKey="depositadas" name="Registrados" fill={cores.serie1} radius={[0, 3, 3, 0]} shape={barraClicavel({ categoria: 'ano', selecionados: filtroAno, onAlternar: alternarAno })} />
                  </BarChart>
                </ResponsiveContainer>
              )}
            </div>
            <div className="flex justify-end mt-1">
              <BotaoExportarPNG refGrafico={refGraficoSoftwares} nomeArquivo="softwares_por_ano" />
            </div>
          </div>
        </div>

        {/* Tabela Vitrine */}
        <div className="cartao-tabela">
          <div className="flex items-center justify-between mb-2 flex-shrink-0">
            <h2 className="text-xs font-semibold text-texto">
              Informações das Produções Intelectuais
            </h2>
            <BotaoExportarCSV dados={vitrine} nomeArquivo="producao_intelectual" colunas={COLUNAS_VITRINE} />
          </div>
          <div className="cartao-tabela-corpo">
            <TabelaPaginada colunas={COLUNAS_VITRINE} dados={vitrine} loading={loadingVitrine} />
          </div>
        </div>
      </div>
    </div>
  )
}
