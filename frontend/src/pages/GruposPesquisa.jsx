import { useState, useEffect, useRef } from 'react'
import { getKPIsGrupos, getFiltrosGrupos, getGruposPorArea, getGrupos } from '../api/index.js'
import SkeletonCard from '../components/SkeletonCard'
import ChipsFiltros from '../components/ChipsFiltros'
import FiltroSelect from '../components/FiltroSelect'
import BotaoLimparFiltros from '../components/BotaoLimparFiltros'
import TabelaPaginada from '../components/TabelaPaginada'
import BotaoExportarCSV from '../components/BotaoExportarCSV'
import BotaoExportarPNG from '../components/BotaoExportarPNG'
import { iconGrupos } from '../assets/icons.js'
import { opcoesFiltro } from '../utils/exibicao'
import { alternarValor, semChave } from '../utils/filtroCruzado'
import BarrasHorizontais from '../components/graficos/BarrasHorizontais'
import DicaFiltro from '../components/graficos/DicaFiltro'
import NumeroAnimado from '../components/NumeroAnimado'

const COLUNAS = [
  { key: 'nome_grupo',        label: 'NOME DO GRUPO', longo: true },
  { key: 'nome_lider',        label: 'NOME DO LÍDER', tipo: 'pessoas' },
  { key: 'area_predominante', label: 'ÁREA PREDOMINANTE' },
  { key: 'ultimo_envio',      label: 'ÚLTIMO ENVIO', curta: true },
  { key: 'status',            label: 'SITUAÇÃO', curta: true },
]

function fa(arr) { return arr.length > 0 ? arr : undefined }

function CardGrupos({ valor, loading }) {
  if (loading) return <SkeletonCard />
  return (
    <div className="cartao-kpi h-full bg-faixa text-white rounded-xl px-4 py-4 flex flex-col items-center justify-center text-center">
      <p className="text-xs font-bold uppercase tracking-wide opacity-80">Grupos de Pesquisa</p>
      <img src={iconGrupos} alt="" className="w-7 h-7 object-contain mt-2 opacity-90" />
      <p className="text-3xl font-bold mt-2 tabular-nums"><NumeroAnimado valor={valor} /></p>
    </div>
  )
}

export default function GruposPesquisa() {
  const [kpis,         setKpis]         = useState({})
  const [opcoes,       setOpcoes]       = useState({})
  const [dadosPorArea, setDadosPorArea] = useState([])
  const [grupos,       setGrupos]       = useState([])

  const [filtroNome, setFiltroNome] = useState([])
  const [filtroArea, setFiltroArea] = useState([])
  const [filtroAno,  setFiltroAno]  = useState([])

  const [loadingKpis,    setLoadingKpis]    = useState(true)
  const [loadingGrafico, setLoadingGrafico] = useState(true)
  const [loadingTabela,  setLoadingTabela]  = useState(true)

  const refGrafico = useRef(null)

  const filtrosAtivos = {
    nome_grupo:        fa(filtroNome),
    area_predominante: fa(filtroArea),
    ultimo_envio:      fa(filtroAno),
  }

  useEffect(() => {
    getKPIsGrupos().then(setKpis).catch(() => {}).finally(() => setLoadingKpis(false))
  }, [])

  useEffect(() => {
    getFiltrosGrupos(filtrosAtivos).then(setOpcoes).catch(() => {})
  }, [filtroNome, filtroArea, filtroAno]) // eslint-disable-line

  useEffect(() => {
    setLoadingGrafico(true)
    getGruposPorArea(semChave(filtrosAtivos, 'area_predominante'))
      .then((data) => setDadosPorArea(Array.isArray(data) ? data : []))
      .catch(() => {})
      .finally(() => setLoadingGrafico(false))
  }, [filtroNome, filtroArea, filtroAno]) // eslint-disable-line

  useEffect(() => {
    setLoadingTabela(true)
    getGrupos({ ...filtrosAtivos, limit: 9999 })
      .then((data) => setGrupos(Array.isArray(data) ? data : (data.items ?? [])))
      .catch(() => {})
      .finally(() => setLoadingTabela(false))
  }, [filtroNome, filtroArea, filtroAno]) // eslint-disable-line

  const alternarArea = (v) => setFiltroArea((atual) => alternarValor(atual, v))

  function limparFiltros() {
    setFiltroNome([])
    setFiltroArea([])
    setFiltroAno([])
  }

  // Mesmos campos nos seletores e nos chips de filtros ativos.
  const campos = [
    { rotulo: 'Nome do Grupo', valor: filtroNome, alterar: setFiltroNome, opcoes: opcoesFiltro(opcoes.nomes) },
    { rotulo: 'Área', valor: filtroArea, alterar: setFiltroArea, opcoes: opcoesFiltro(opcoes.areas) },
    { rotulo: 'Ano de Atualização', valor: filtroAno, alterar: setFiltroAno, opcoes: opcoesFiltro(opcoes.anos_envio) },
  ]

  return (
    <div className="pagina-com-tabela">

      {/* ── Top: Card + Gráfico + Filtros ── */}
      <div className="pagina-topo-tres lg:h-[250px]">

        {/* Card */}
        <div className="lg:w-44 lg:flex-shrink-0">
          <CardGrupos valor={kpis.total_grupos} loading={loadingKpis} />
        </div>

        {/* Gráfico */}
        <div className="topo-grafico bg-superficie rounded-xl p-3 shadow-sm">
          <div ref={refGrafico}>
            <h3 className="text-xs font-semibold text-center text-texto mb-1">
              Nº de Grupos por Área Predominante
            </h3>
            <DicaFiltro />
            {loadingGrafico ? (
              <div className="h-40 flex items-center justify-center text-texto-suave text-xs">Carregando…</div>
            ) : (
              <BarrasHorizontais dados={dadosPorArea} categoria="area" selecionados={filtroArea} onAlternar={alternarArea} nomeSerie="Grupos" alturaMax={150} />
            )}
          </div>
          <div className="flex justify-end mt-1">
            <BotaoExportarPNG refGrafico={refGrafico} nomeArquivo="grupos_por_area" />
          </div>
        </div>

        {/* Filtros */}
        <div className="lg:w-44 lg:flex-shrink-0">
          <div className="bg-superficie rounded-xl p-3 shadow-sm h-full space-y-2">
            {campos.map((c) => (
              <FiltroSelect key={c.rotulo} label={c.rotulo} value={c.valor} onChange={c.alterar} options={c.opcoes} />
            ))}
            <BotaoLimparFiltros onClick={limparFiltros} />
          </div>
        </div>
      </div>

      <ChipsFiltros campos={campos} onLimpar={limparFiltros} />

      {/* ── Tabela ── */}
      <div className="cartao-tabela">
        <div className="flex items-center justify-between mb-2 flex-shrink-0">
          <h3 className="text-xs font-semibold text-texto">
            Informações dos Grupos de Pesquisas
          </h3>
          <BotaoExportarCSV dados={grupos} nomeArquivo="grupos" colunas={COLUNAS} />
        </div>
        <div className="cartao-tabela-corpo">
          <TabelaPaginada colunas={COLUNAS} dados={grupos} loading={loadingTabela} />
        </div>
      </div>
    </div>
  )
}
