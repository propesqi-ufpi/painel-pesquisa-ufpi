import { useEffect, useRef, useState } from 'react'

/*
 * Busca na API ligada a uma chave (INF-06).
 *
 *   const [dados, carregando] = useBusca(() => getAlgo(filtrosAtivos), filtrosAtivos, [])
 *
 * Refaz a busca quando `chave` muda (por identidade: use o `ativos` do
 * useFiltros, que só muda quando o filtro muda, ou uma string fixa para buscas
 * únicas). `carregando` é derivado: vale true enquanto a última resposta não
 * for da chave atual, então nenhum setState roda dentro do corpo do efeito.
 *
 * Respostas que chegam depois de a chave mudar são descartadas: clicar rápido
 * em dois filtros não deixa a resposta antiga sobrescrever a nova. Em erro,
 * mantém os dados anteriores e encerra o carregamento.
 */

const NENHUMA = Symbol('nenhuma resposta ainda')

export default function useBusca(buscar, chave, inicial) {
  const [estado, setEstado] = useState({ chave: NENHUMA, dados: inicial })

  // A função de busca muda a cada render (é uma arrow na página); a busca
  // só deve refazer quando a chave muda, então guardamos a mais recente aqui.
  const buscarAtual = useRef(buscar)
  useEffect(() => {
    buscarAtual.current = buscar
  })

  useEffect(() => {
    let vigente = true
    Promise.resolve()
      .then(() => buscarAtual.current())
      .then(
        (dados) => { if (vigente) setEstado({ chave, dados }) },
        () => { if (vigente) setEstado((anterior) => ({ chave, dados: anterior.dados })) },
      )
    return () => { vigente = false }
  }, [chave])

  return [estado.dados, estado.chave !== chave]
}

/** A API devolve lista pura ou { items }: normaliza para lista. */
export function comoLista(dados) {
  if (Array.isArray(dados)) return dados
  return dados?.items ?? []
}
