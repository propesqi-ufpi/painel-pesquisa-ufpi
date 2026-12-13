const CITACAO = /\[(\d+(?:\s*,\s*\d+)*)\](?![([:])/g
const CODIGO = /(```[\s\S]*?```|`[^`\n]*`)/

/** Transforma cada [n] que tem fonte com endereço em um link para ela. */
export function ligarCitacoes(texto, fontes = []) {
  const enderecos = new Map(
    fontes.filter((f) => /^https?:/.test(f.url)).map((f) => [f.n, `${f.url}#page=${f.pagina}`])
  )
  return texto
    .split(CODIGO)
    .map((parte, i) =>
      i % 2
        ? parte // dentro de código, fica como está
        : parte.replace(CITACAO, (original, numeros) =>
            numeros
              .split(',')
              .map(Number)
              .map((n) => (enderecos.has(n) ? `[\\[${n}\\]](<${enderecos.get(n)}>)` : `\\[${n}\\]`))
              .join(' ')
          )
    )
    .join('')
}
