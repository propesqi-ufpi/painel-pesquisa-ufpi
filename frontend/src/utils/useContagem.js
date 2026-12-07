import { useEffect, useRef, useState } from 'react'

/*
 * Contagem animada (VIS-05): o número sobe do valor anterior até o novo em
 * `duracao` ms, com desaceleração no fim. Sem animação quando o sistema pede
 * menos movimento (prefers-reduced-motion) ou quando o valor não é número.
 */

export function prefereMenosMovimento() {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return true
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

const desacelerar = (t) => 1 - (1 - t) ** 3

export default function useContagem(alvo, { duracao = 700 } = {}) {
  const numerico = typeof alvo === 'number' && Number.isFinite(alvo)
  const [atual, setAtual] = useState(() => (numerico && !prefereMenosMovimento() ? 0 : alvo))
  // Último número que esteve na tela: a próxima contagem parte dele. Guardar
  // o que foi exibido (e não o alvo) mantém a contagem certa mesmo quando o
  // efeito é desmontado e remontado no meio (StrictMode, troca rápida de filtro).
  const exibido = useRef(typeof atual === 'number' ? atual : 0)

  useEffect(() => {
    if (!numerico || prefereMenosMovimento()) {
      exibido.current = numerico ? alvo : 0
      return undefined
    }
    const inicio = exibido.current
    if (inicio === alvo) return undefined
    let quadro
    const t0 = performance.now()
    const passo = (agora) => {
      const t = Math.min(1, (agora - t0) / duracao)
      const v = t < 1 ? Math.round(inicio + (alvo - inicio) * desacelerar(t)) : alvo
      exibido.current = v
      setAtual(v)
      if (t < 1) quadro = requestAnimationFrame(passo)
    }
    quadro = requestAnimationFrame(passo)
    return () => cancelAnimationFrame(quadro)
  }, [alvo, numerico, duracao])

  // Sem animação, mostra o alvo direto (inclusive textos como "R$ 1,2 mi").
  return numerico && !prefereMenosMovimento() ? atual : alvo
}
