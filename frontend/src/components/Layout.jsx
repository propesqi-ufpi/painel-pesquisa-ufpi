import { useState } from 'react'
import { Outlet } from 'react-router-dom'
import Sidebar from './Sidebar'
import Header from './Header'
import { useSidebarRecolhida } from '../utils/useSidebarRecolhida'

export default function Layout() {
  const [sidebarAberta, setSidebarAberta] = useState(false)
  const [recolhida, alternarRecolhida] = useSidebarRecolhida()

  return (
    <div className="flex h-screen bg-fundo">
      {/* Primeiro item do Tab: pula o menu lateral e vai direto ao conteúdo (WCAG 2.4.1). */}
      <a
        href="#conteudo"
        className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-[100] focus:rounded-lg focus:bg-azul focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-sobre-azul focus:shadow-lg"
      >
        Pular para o conteúdo
      </a>
      <Sidebar
        isOpen={sidebarAberta}
        onClose={() => setSidebarAberta(false)}
        recolhida={recolhida}
        onAlternarRecolhida={alternarRecolhida}
      />
      <div className="flex-1 flex flex-col overflow-hidden">
        <Header onMenuClick={() => setSidebarAberta(true)} />
        {/* A página rola aqui. Páginas só de gráficos ocupam a tela a partir de lg;
            as com tabela rolam, e a tabela rola por dentro (ver index.css). */}
        <main id="conteudo" tabIndex={-1} className="flex-1 overflow-y-auto p-3 sm:p-4 focus:outline-none">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
