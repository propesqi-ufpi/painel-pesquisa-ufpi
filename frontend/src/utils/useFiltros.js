import { useCallback, useMemo } from 'react'
import { useSearchParams } from 'react-router-dom'

/*
 * Filtros da página guardados no endereço (?centro=CCN&centro=CCE&ano=2024).
 * O link filtrado pode ser compartilhado, e o filtro sobrevive ao recarregar e
 * ao voltar de outra página.
 *
 * `definicao` mapeia o parâmetro da API para o tipo do filtro:
 *   'lista'  seleção múltipla, vira um array (chave repetida na URL)
 *   'texto'  busca livre, vira uma string
 *
 * Devolve:
 *   campo(chave)  par [valor, alterar], como o de um useState; `alterar` aceita
 *                 também uma função (atual) => novo
 *   ativos        objeto para a API, sem os filtros vazios; só muda de
 *                 identidade quando o filtro muda, então serve de dependência
 *                 de useEffect
 *   limpar()      zera todos os filtros da página de uma vez
 *
 * Parâmetros da URL que não estão na definição ficam intocados.
 */

function lerValor(params, chave, tipo) {
  if (tipo === 'texto') return params.get(chave) ?? ''
  return params.getAll(chave).filter((v) => v !== '')
}

function escreverValor(params, chave, tipo, valor) {
  params.delete(chave)
  if (tipo === 'texto') {
    if (valor) params.set(chave, valor)
    return
  }
  for (const v of valor ?? []) {
    if (v !== null && v !== undefined && v !== '') params.append(chave, String(v))
  }
}

export default function useFiltros(definicao) {
  const [params, setParams] = useSearchParams()
  const chaves = Object.keys(definicao)

  // Texto canônico só com as chaves da página: base estável para o memo.
  const assinatura = chaves
    .map((c) => {
      const v = lerValor(params, c, definicao[c])
      return `${c}=${Array.isArray(v) ? v.join('\u0001') : v}`
    })
    .join('&')

  const ativos = useMemo(() => {
    const resultado = {}
    for (const c of chaves) {
      const v = lerValor(params, c, definicao[c])
      resultado[c] = (Array.isArray(v) ? v.length > 0 : v !== '') ? v : undefined
    }
    return resultado
  }, [assinatura]) // eslint-disable-line react-hooks/exhaustive-deps -- a assinatura resume params e definicao

  const alterar = useCallback(
    (chave, novo) => {
      setParams(
        (anteriores) => {
          const proximos = new URLSearchParams(anteriores)
          const tipo = definicao[chave]
          const valor = typeof novo === 'function' ? novo(lerValor(anteriores, chave, tipo)) : novo
          escreverValor(proximos, chave, tipo, valor)
          return proximos
        },
        { replace: true },
      )
    },
    [setParams], // eslint-disable-line react-hooks/exhaustive-deps -- definicao é constante por página
  )

  const campo = (chave) => [lerValor(params, chave, definicao[chave]), (novo) => alterar(chave, novo)]

  const limpar = useCallback(() => {
    setParams(
      (anteriores) => {
        const proximos = new URLSearchParams(anteriores)
        for (const c of Object.keys(definicao)) proximos.delete(c)
        return proximos
      },
      { replace: true },
    )
  }, [setParams]) // eslint-disable-line react-hooks/exhaustive-deps -- definicao é constante por página

  return { campo, ativos, limpar }
}
