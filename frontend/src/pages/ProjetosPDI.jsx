import { useRef } from 'react'
import { getKPIsProjetosPDI, getFiltrosPDI, getPorAreaPDI, getPorCentroPDI, getPorCoordenadorPDI, getProjetosPDI } from '../api/index.js'
import CardMetrica from '../components/CardMetrica'
import SkeletonCard from '../components/SkeletonCard'
import ChipsFiltros from '../components/ChipsFiltros'
import FiltroSelect from '../components/FiltroSelect'
import BotaoLimparFiltros from '../components/BotaoLimparFiltros'
import TabelaPaginada from '../components/TabelaPaginada'
import BotaoExportarCSV from '../components/BotaoExportarCSV'
import BotaoExportarPNG from '../components/BotaoExportarPNG'
import { iconConcluidos, iconEmAndamento } from '../assets/icons.js'
import { opcoesFiltro } from '../utils/exibicao'
import { alternarValor, semChave } from '../utils/filtroCruzado'
import useFiltros from '../utils/useFiltros'
import BarrasHorizontais from '../components/graficos/BarrasHorizontais'
import DicaFiltro from '../components/graficos/DicaFiltro'
import useBusca, { comoLista } from '../utils/useBusca'

// Parâmetros da API guardados na URL (TAB-04).
const FILTROS = {
  ano_inicio:  'lista',
  ano_termino: 'lista',
  centro:      'lista',
  natureza:    'lista',
  area:        'lista',
  situacao:    'lista',
  coordenador: 'lista', // vem do clique no gráfico de coordenadores (DAD-04)
}

const COLUNAS = [
  { key: 'titulo',      label: 'PROJETOS', longo: true },
  { key: 'centro',      label: 'CENTRO' },
  { key: 'coordenador', label: 'COORDENADORES', tipo: 'pessoas' },
  { key: 'natureza',    label: 'NATUREZA' },
  { key: 'situacao',    label: 'SITUAÇÃO', curta: true },
  { key: 'area',        label: 'ÁREA DO CONHECIMENTO' },
]

export default function ProjetosPDI() {

  const { campo, ativos: filtrosAtivos, limpar: limparFiltros } = useFiltros(FILTROS)
  const [filtroAnoInicio, setFiltroAnoInicio] = campo('ano_inicio')
  const [filtroAnoTermino, setFiltroAnoTermino] = campo('ano_termino')
  const [filtroCentro, setFiltroCentro] = campo('centro')
  const [filtroNatureza, setFiltroNatureza] = campo('natureza')
  const [filtroArea, setFiltroArea] = campo('area')
  const [filtroSituacao, setFiltroSituacao] = campo('situacao')
  const [filtroCoordenador, setFiltroCoordenador] = campo('coordenador')

  const refGraficoArea   = useRef(null)
  const refGraficoCentro = useRef(null)
  const refGraficoCoordenador = useRef(null)

  const [kpis, loadingKpis] = useBusca(getKPIsProjetosPDI, 'kpis', {})
  const [opcoes] = useBusca(() => getFiltrosPDI(filtrosAtivos), filtrosAtivos, {})
  // Cada gráfico ignora o próprio filtro: mostra todas as barras e destaca as selecionadas.
  const [graficos, loadingGraficos] = useBusca(
    () => Promise.all([
      getPorAreaPDI(semChave(filtrosAtivos, 'area')),
      getPorCentroPDI(semChave(filtrosAtivos, 'centro')),
      getPorCoordenadorPDI(semChave(filtrosAtivos, 'coordenador')),
    ]).then(([area, centro, coordenador]) => ({ area, centro, coordenador })),
    filtrosAtivos, { area: [], centro: [], coordenador: [] })
  const dadosPorArea = graficos.area
  const dadosPorCentro = graficos.centro
  const [projetos, loadingTabela] = useBusca(
    () => getProjetosPDI({ ...filtrosAtivos, limit: 9999 }).then(comoLista), filtrosAtivos, [])

  const alternarArea   = (v) => setFiltroArea((atual) => alternarValor(atual, v))
  const alternarCentro = (v) => setFiltroCentro((atual) => alternarValor(atual, v))
  const alternarCoordenador = (v) => setFiltroCoordenador((atual) => alternarValor(atual, v))

  // Mesmos campos nos seletores e nos chips de filtros ativos.
  const campos = [
    { rotulo: 'Ano Início', valor: filtroAnoInicio, alterar: setFiltroAnoInicio, opcoes: opcoesFiltro(opcoes.anos_inicio) },
    { rotulo: 'Ano Término', valor: filtroAnoTermino, alterar: setFiltroAnoTermino, opcoes: opcoesFiltro(opcoes.anos_termino) },
    { rotulo: 'Centro/Campi', valor: filtroCentro, alterar: setFiltroCentro, opcoes: opcoesFiltro(opcoes.centros) },
    { rotulo: 'Natureza', valor: filtroNatureza, alterar: setFiltroNatureza, opcoes: opcoesFiltro(opcoes.naturezas) },
    { rotulo: 'Área', valor: filtroArea, alterar: setFiltroArea, opcoes: opcoesFiltro(opcoes.areas) },
    { rotulo: 'Situação', valor: filtroSituacao, alterar: setFiltroSituacao, opcoes: opcoesFiltro(opcoes.situacoes) },
  ]
  // Coordenador não tem seletor (são mais de 1.500 pessoas): entra pelo gráfico e sai pelo chip.
  const camposChips = [...campos, { rotulo: 'Coordenador', valor: filtroCoordenador, alterar: setFiltroCoordenador }]

  return (
    <div className="pagina-com-tabela">

      {/* ── Linha 1: KPI Cards + Filtros ── */}
      <div className="pagina-topo">

        {/* Cards */}
        <div className="grid grid-cols-2 gap-3 lg:w-56 lg:flex-shrink-0">
          {loadingKpis ? (
            <><SkeletonCard /><SkeletonCard /></>
          ) : (
            <>
              <CardMetrica titulo="Concluídos"    valor={kpis.total_concluidos}   icone={iconConcluidos} />
              <CardMetrica titulo="Em Andamento"  valor={kpis.total_em_andamento} icone={iconEmAndamento} />
            </>
          )}
        </div>

        {/* Filtros */}
        <div className="lg:flex-1 bg-superficie rounded-xl p-3 shadow-sm">
          <div className="grade-filtros">
            {campos.map((c) => (
              <FiltroSelect key={c.rotulo} label={c.rotulo} value={c.valor} onChange={c.alterar} options={c.opcoes} />
            ))}
            <div className="flex items-end"><BotaoLimparFiltros onClick={limparFiltros} /></div>
          </div>
        </div>
      </div>

      <ChipsFiltros campos={camposChips} onLimpar={limparFiltros} />

      {/* ── Linha 2: Gráficos + Tabela ── */}
      {/* Gráficos lado a lado */}
      <div className="pagina-graficos">

        <div className="bg-superficie rounded-xl p-3 shadow-sm">
          <div ref={refGraficoArea}>
            <h2 className="text-xs font-semibold text-center text-texto mb-2">
              Nº de Projetos x Área do Conhecimento
            </h2>
            <DicaFiltro />
            {loadingGraficos ? (
              <div className="h-40 flex items-center justify-center text-texto-suave text-xs">Carregando…</div>
            ) : (
              <BarrasHorizontais dados={dadosPorArea} categoria="area" selecionados={filtroArea} onAlternar={alternarArea} nomeSerie="Projetos" alturaMax={210} />
            )}
          </div>
          <div className="flex justify-end mt-1">
            <BotaoExportarPNG refGrafico={refGraficoArea} nomeArquivo="projetos_por_area" />
          </div>
        </div>

        <div className="bg-superficie rounded-xl p-3 shadow-sm">
          <div ref={refGraficoCentro}>
            <h2 className="text-xs font-semibold text-center text-texto mb-2">
              Nº de Projetos x Centros/Campus
            </h2>
            <DicaFiltro />
            {loadingGraficos ? (
              <div className="h-40 flex items-center justify-center text-texto-suave text-xs">Carregando…</div>
            ) : (
              <BarrasHorizontais dados={dadosPorCentro} categoria="centro" selecionados={filtroCentro} onAlternar={alternarCentro} nomeSerie="Projetos" alturaMax={210} />
            )}
          </div>
          <div className="flex justify-end mt-1">
            <BotaoExportarPNG refGrafico={refGraficoCentro} nomeArquivo="projetos_por_centro" />
          </div>
        </div>

        <div className="bg-superficie rounded-xl p-3 shadow-sm lg:col-span-2">
          <div ref={refGraficoCoordenador}>
            <h2 className="text-xs font-semibold text-center text-texto mb-2">
              Coordenadores com mais projetos (10 primeiros)
            </h2>
            <DicaFiltro />
            {loadingGraficos ? (
              <div className="h-40 flex items-center justify-center text-texto-suave text-xs">Carregando…</div>
            ) : (
              <BarrasHorizontais dados={graficos.coordenador} categoria="coordenador" selecionados={filtroCoordenador} onAlternar={alternarCoordenador} nomeSerie="Projetos" alturaMax={310} />
            )}
          </div>
          <div className="flex justify-end mt-1">
            <BotaoExportarPNG refGrafico={refGraficoCoordenador} nomeArquivo="projetos_por_coordenador" />
          </div>
        </div>
      </div>

      {/* Tabela */}
      <div className="cartao-tabela">
        <div className="flex items-center justify-between mb-2 flex-shrink-0">
          <h2 className="text-xs font-semibold text-texto">
            Informações dos Projetos de Pesquisas
          </h2>
          <BotaoExportarCSV dados={projetos} nomeArquivo="projetos_pdi" colunas={COLUNAS} />
        </div>
        <div className="cartao-tabela-corpo">
          <TabelaPaginada colunas={COLUNAS} dados={projetos} loading={loadingTabela} />
        </div>
      </div>
    </div>
  )
}
