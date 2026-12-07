import useContagem from '../utils/useContagem'
import { formatarNumero } from '../utils/numeros'

/**
 * Valor de KPI com contagem animada. Números ganham ponto de milhar; textos
 * já formatados (ex.: "R$ 1,2 mi") aparecem como vieram; vazio vira "—".
 */
export default function NumeroAnimado({ valor }) {
  const mostrado = useContagem(valor)
  if (valor === null || valor === undefined || valor === '') return '—'
  if (typeof valor !== 'number') return valor
  return formatarNumero(mostrado)
}
