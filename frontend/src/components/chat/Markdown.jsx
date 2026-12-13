// Resposta do assistente em Markdown. O react-markdown não interpreta HTML; as
// imagens ficam de fora para o texto do modelo não buscar nada em outro servidor.
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { ligarCitacoes } from '../../utils/citacoes'

const componentes = {
  a: ({ href, children }) => (
    <a href={href} target="_blank" rel="noreferrer">
      {children}
    </a>
  ),
  // A tabela rola sozinha no celular, sem alargar a conversa.
  table: ({ children }) => (
    <div className="overflow-x-auto">
      <table>{children}</table>
    </div>
  ),
}

export default function Markdown({ texto, fontes }) {
  return (
    <div className="md leading-relaxed">
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={componentes} disallowedElements={['img']}>
        {ligarCitacoes(texto, fontes)}
      </ReactMarkdown>
    </div>
  )
}
