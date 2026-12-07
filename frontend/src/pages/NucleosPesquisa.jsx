import { useState, useEffect, useRef } from 'react'
import { getKPIsNucleos, getFiltrosNucleos, getNucleosPorCentro, getNucleos } from '../api/index.js'
import CardMetrica from '../components/CardMetrica'
import SkeletonCard from '../components/SkeletonCard'
import ChipsFiltros from '../components/ChipsFiltros'
import FiltroSelect from '../components/FiltroSelect'
import BotaoLimparFiltros from '../components/BotaoLimparFiltros'
import TabelaPaginada from '../components/TabelaPaginada'
import BotaoExportarCSV from '../components/BotaoExportarCSV'
import BotaoExportarPNG from '../components/BotaoExportarPNG'
import { iconNucleos, iconNucleosAtivos, iconNucleosInativos } from '../assets/icons.js'
import { opcoesFiltro } from '../utils/exibicao'
import { alternarValor, semChave } from '../utils/filtroCruzado'
import useFiltros from '../utils/useFiltros'
import BarrasHorizontais from '../components/graficos/BarrasHorizontais'
import DicaFiltro from '../components/graficos/DicaFiltro'

// Parâmetros da API guardados na URL (TAB-04).
const FILTROS = {
  centro_campus: 'lista',
  vinculacao:    'lista',
  ano_resolucao: 'lista',
  denominacao:   'lista',
}

const COLUNAS = [
  { key: 'denominacao',   label: 'DENOMINAÇÃO', longo: true },
  { key: 'centro_campus', label: 'CENTRO/CAMPUS' },
  { key: 'coordenador',   label: 'COORDENADOR', tipo: 'pessoas' },
  { key: 'ano_resolucao', label: 'ANO DA RESOLUÇÃO', curta: true },
]

export default function NucleosPesquisa() {
  const [kpis,           setKpis]           = useState({})
  const [opcoes,         setOpcoes]         = useState({})
  const [dadosPorCentro, setDadosPorCentro] = useState([])
  const [nucleos,        setNucleos]        = useState([])

  const { campo, ativos: filtrosAtivos, limpar: limparFiltros } = useFiltros(FILTROS)
  const [filtroCentro, setFiltroCentro] = campo('centro_campus')
  const [filtroVinculacao, setFiltroVinculacao] = campo('vinculacao')
  const [filtroAno, setFiltroAno] = campo('ano_resolucao')
  const [filtroDenominacao, setFiltroDenominacao] = campo('denominacao')

  const [loadingKpis,    setLoadingKpis]    = useState(true)
  const [loadingGrafico, setLoadingGrafico] = useState(true)
  const [loadingTabela,  setLoadingTabela]  = useState(true)

  const refGrafico = useRef(null)

  useEffect(() => {
    getKPIsNucleos().then(setKpis).catch(() => {}).finally(() => setLoadingKpis(false))
  }, [])

  useEffect(() => {
    getFiltrosNucleos(filtrosAtivos).then(setOpcoes).catch(() => {})
  }, [filtrosAtivos])

  useEffect(() => {
    setLoadingGrafico(true)
    getNucleosPorCentro(semChave(filtrosAtivos, 'centro_campus')).then(setDadosPorCentro).catch(() => {}).finally(() => setLoadingGrafico(false))
  }, [filtrosAtivos])

  useEffect(() => {
    setLoadingTabela(true)
    getNucleos({ ...filtrosAtivos, limit: 9999 })
      .then((data) => setNucleos(Array.isArray(data) ? data : (data.items ?? [])))
      .catch(() => {})
      .finally(() => setLoadingTabela(false))
  }, [filtrosAtivos])

  const alternarCentro = (v) => setFiltroCentro((atual) => alternarValor(atual, v))

  // Mesmos campos nos seletores e nos chips de filtros ativos.
  const campos = [
    { rotulo: 'Centro/Campi', valor: filtroCentro, alterar: setFiltroCentro, opcoes: opcoesFiltro(opcoes.centros) },
    { rotulo: 'Vinculação', valor: filtroVinculacao, alterar: setFiltroVinculacao, opcoes: opcoesFiltro(opcoes.vinculacoes) },
    { rotulo: 'Ano', valor: filtroAno, alterar: setFiltroAno, opcoes: opcoesFiltro(opcoes.anos) },
    { rotulo: 'Núcleos', valor: filtroDenominacao, alterar: setFiltroDenominacao, opcoes: opcoesFiltro(opcoes.nucleos) },
  ]

  return (
    <div className="pagina-com-tabela">

      {/* ── Linha 1: Cards + Filtros ── */}
      <div className="pagina-topo">

        <div className="grid grid-cols-3 gap-3 lg:w-72 lg:flex-shrink-0">
          {loadingKpis ? (
            <><SkeletonCard /><SkeletonCard /><SkeletonCard /></>
          ) : (
            <>
              <CardMetrica titulo="Total"    valor={kpis.total_nucleos}   icone={iconNucleos} />
              <CardMetrica titulo="Ativos"   valor={kpis.total_ativos}    icone={iconNucleosAtivos} />
              <CardMetrica titulo="Inativos" valor={kpis.total_inativos}  icone={iconNucleosInativos} />
            </>
          )}
        </div>

        <div className="lg:flex-1 bg-superficie rounded-xl p-3 shadow-sm">
          <div className="grade-filtros lg:grid-cols-4">
            {campos.map((c) => (
              <FiltroSelect key={c.rotulo} label={c.rotulo} value={c.valor} onChange={c.alterar} options={c.opcoes} />
            ))}
            <div className="flex items-end"><BotaoLimparFiltros onClick={limparFiltros} /></div>
          </div>
        </div>
      </div>

      <ChipsFiltros campos={campos} onLimpar={limparFiltros} />

      {/* ── Linha 2: Gráfico + Tabela ── */}
      {/* Gráfico */}
      <div className="bg-superficie rounded-xl p-3 shadow-sm flex flex-col">
        <div ref={refGrafico}>
          <h2 className="text-xs font-semibold text-center text-texto mb-2">
            Nº de Núcleos x Centro/Campi
          </h2>
          <DicaFiltro />
          {loadingGrafico ? (
            <div className="h-48 flex items-center justify-center text-texto-suave text-xs">Carregando…</div>
          ) : (
            <BarrasHorizontais dados={dadosPorCentro} categoria="centro" selecionados={filtroCentro} onAlternar={alternarCentro} nomeSerie="Núcleos" alturaMax={260} />
          )}
        </div>
        <div className="flex justify-end mt-1">
          <BotaoExportarPNG refGrafico={refGrafico} nomeArquivo="nucleos_por_centro" />
        </div>
      </div>

      {/* Tabela */}
      <div className="cartao-tabela">
        <div className="flex items-center justify-between mb-2 flex-shrink-0">
          <h2 className="text-xs font-semibold text-texto">
            Informações dos Núcleos de Pesquisa
          </h2>
          <BotaoExportarCSV dados={nucleos} nomeArquivo="nucleos" colunas={COLUNAS} />
        </div>
        <div className="cartao-tabela-corpo">
          <TabelaPaginada colunas={COLUNAS} dados={nucleos} loading={loadingTabela} />
        </div>
      </div>
    </div>
  )
}
