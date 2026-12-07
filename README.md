# Painel de Pesquisa, Desenvolvimento e Inovação — UFPI
 
Sistema web de *dashboard* analítico desenvolvido como Trabalho de Conclusão de Curso (TCC) do Bacharelado em Ciência da Computação da Universidade Federal do Piauí (UFPI).
 
O sistema converte o painel institucional, anteriormente mantido em planilhas eletrônicas dispersas e em um arquivo Power BI, em uma aplicação web acessível via navegador. A plataforma centraliza dez domínios de indicadores de Pesquisa, Desenvolvimento e Inovação (P&D&I) da universidade, oferecendo autenticação, filtros interativos, visualizações gráficas e exportação de dados.
 
🔗 **Sistema em produção:** [painel-propesqi-ufpi.vercel.app](https://painel-propesqi-ufpi.vercel.app)
📦 **Repositório da equipe:** [github.com/propesqi-ufpi/painel-pesquisa-ufpi](https://github.com/propesqi-ufpi/painel-pesquisa-ufpi), mantido pela PROPESQI a partir do original de [emerymoriconi/painel-pesquisa-ufpi](https://github.com/emerymoriconi/painel-pesquisa-ufpi)
🗂️ **Quadro de tarefas:** [github.com/orgs/propesqi-ufpi/projects/1](https://github.com/orgs/propesqi-ufpi/projects/1)
 
## Sumário
 
- [Visão geral](#visão-geral)
- [Acesso ao sistema em produção](#acesso-ao-sistema-em-produção)
- [Arquitetura](#arquitetura)
- [Stack tecnológica](#stack-tecnológica)
- [Pré-requisitos](#pré-requisitos)
- [Como executar](#como-executar)
- [Desenvolvimento sem Docker (Linux/macOS)](#desenvolvimento-sem-docker-linuxmacos)
- [Variáveis de ambiente](#variáveis-de-ambiente)
- [Módulos do sistema](#módulos-do-sistema)
- [Testes](#testes)
- [Integração contínua e implantação](#integração-contínua-e-implantação)
- [Documentação da API](#documentação-da-api)
- [Estrutura do repositório](#estrutura-do-repositório)
## Visão geral
 
O fluxo de dados do sistema segue um pipeline que parte de planilhas Excel fornecidas pela administração da UFPI, passa por um processo de normalização e validação em Python, é persistido em um banco de dados relacional e é exposto por uma API REST autenticada, consumida por uma interface web interativa.
 
```
Excel (.xlsx) → Importação (Pandas) → PostgreSQL → API (FastAPI) → Interface (React)
```
 
## Acesso ao sistema em produção
 
O sistema está publicamente disponível, sem necessidade de instalação local:
 
| Serviço | URL |
|---|---|
| Interface web | https://painel-propesqi-ufpi.vercel.app |
 
A aplicação é hospedada em três serviços de nuvem gratuitos e desacoplados (ver [Arquitetura](#arquitetura)): o *frontend* na Vercel, a API na Render e o banco de dados na Neon. Por conta do nível gratuito desses serviços, é importante observar:
 
- **Cold start do backend:** se a API ficar 15 minutos sem uso, ela entra em modo de inatividade. A primeira requisição após esse período pode levar de 30 a 60 segundos para responder, enquanto o serviço é reativado. O workflow `Manter a API acordada` faz um ping no `/health` a cada 10 minutos, das 7h às 18h50 em dias úteis, para evitar isso no horário de uso.
- **Banco de dados:** o *branch* computacional do Neon é congelado após 5 dias sem atividade, mas os dados permanecem preservados e consultáveis assim que reativado.
- **Credenciais de acesso:** não há autocadastro. As contas são criadas por um administrador (ver [Credenciais de acesso](#credenciais-de-acesso-padrão)); peça a sua à coordenação da PROPESQI.
Para rodar o projeto localmente (por exemplo, para desenvolvimento ou testes com dados próprios), siga as instruções a partir da seção [Como executar](#como-executar).
 
## Arquitetura
 
O sistema é dividido em três camadas principais, orquestradas via Docker Compose:
 
- **Banco de dados (PostgreSQL):** persiste os dados em doze tabelas relacionais: dez de domínio (projetos, propriedade intelectual, núcleos de pesquisa, entre outros), `usuarios` (contas) e `cargas` (histórico de importações, que alimenta a data de "Última atualização"), com o esquema versionado via Alembic.
- **Backend (FastAPI):** expõe uma API REST autenticada via JWT, organizada em onze *routers* — um por domínio —, cada um seguindo um padrão consistente de *endpoints* de indicadores, filtros, agregações, listagem paginada e consulta individual.
- **Frontend (React):** *Single Page Application* responsável pela renderização dos *dashboards*, filtros dinâmicos e gráficos interativos, consumindo a API por meio de um cliente HTTP centralizado.
Em produção, o Nginx atua como proxy reverso entre o navegador e os serviços de *backend* e *frontend* no ambiente local/containerizado. Na implantação em nuvem (ver [Acesso ao sistema em produção](#acesso-ao-sistema-em-produção)), esse papel é cumprido pela própria Vercel, que hospeda o *frontend* e reescreve as requisições `/api/...` para o *backend*.
 
## Stack tecnológica
 
| Camada | Tecnologias |
|---|---|
| **Backend** | Python 3.13 · FastAPI · SQLAlchemy 2.x · Alembic · Pydantic v2 · python-jose (JWT) · passlib (bcrypt) · Pandas · openpyxl |
| **Frontend** | React 19 · Vite 8 · Tailwind CSS 3.4 · React Router 7 · Axios · Recharts 3 |
| **Infraestrutura** | Docker · Docker Compose · Nginx · Vercel · Render · Neon |
| **Testes e qualidade** | pytest (backend) · Vitest + React Testing Library (frontend) · ESLint · GitHub Actions |
 
## Pré-requisitos
 
> As instruções abaixo são necessárias apenas para executar o projeto **localmente**. Para apenas utilizar o sistema, acesse diretamente o [link em produção](#acesso-ao-sistema-em-produção).
 
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) instalado e em execução
- Arquivos `.xlsx` com os dados de origem posicionados em `backend/data/xlsx/`
## Como executar
 
### 1. Subir os serviços
 
Na raiz do projeto, construa e inicie todos os contêineres (banco de dados, API e *frontend*):
 
```bash
docker compose up --build
```
 
### 2. Aplicar as migrações do banco de dados
 
Na primeira execução, é necessário aplicar o esquema do banco de dados gerenciado pelo Alembic:
 
```bash
docker compose exec api alembic upgrade head
```
 
### 3. Importar os dados das planilhas
 
Também na primeira execução, popule o banco de dados a partir dos arquivos Excel:
 
```bash
docker compose exec api python scripts/import_xlsx.py
```
 
> Esse comando dispara os *importers* específicos de cada domínio (projetos, produção intelectual, núcleos, bolsistas, grupos de pesquisa, infraestrutura), normalizando os dados antes da persistência.

Ao final, a importação mostra o **relatório de qualidade da carga** e o guarda na tabela `cargas`. Ele traz:

- linhas lidas, gravadas e descartadas de cada aba, com a linha do Excel e o motivo (por exemplo, "linha 57: TÍTULO vazio");
- colunas vazias;
- erros de fórmula do Excel (`#N/D`, `#REF!`…) e células vazias gravadas como "nan";
- títulos repetidos e grafias diferentes do mesmo valor ("CNPQ" e "CNPq");
- nomes de pessoas com "e" ambíguo;
- queda de mais de 10% no número de linhas em relação à carga anterior.

A carga nunca é bloqueada: o relatório só avisa. Para ver o relatório do banco atual sem importar nada, rode `python scripts/relatorio_qualidade.py` (ou com `--json`, para o relatório completo). Administradores também consultam o histórico em `GET /cargas` e o relatório da última carga em `GET /cargas/ultima/qualidade`.
 
### 4. Acessar a aplicação
 
| Serviço | URL |
|---|---|
| Interface web (*frontend*) | http://localhost |
| Documentação interativa da API (Swagger) | http://localhost:8000/docs |
| Verificação de saúde da API | http://localhost:8000/health |
 
### Credenciais de acesso padrão
 
O sistema possui um usuário administrador configurado via variáveis de ambiente, sem necessidade de cadastro prévio no banco de dados:
 
- **Usuário:** `admin`
- **Senha:** definida pelo *hash* informado na variável de ambiente `ADMIN_PASSWORD_HASH`

Não há autocadastro. Novas contas ficam na tabela `usuarios`, com senha protegida por *hash bcrypt*, e são criadas de duas formas:

- **Pelo painel:** um administrador logado abre `/cadastro` (a API recusa com 403 quem não é administrador).
- **Pelo terminal, direto no banco:** `python scripts/usuarios.py criar <usuario>`. O mesmo script lista (`listar`) e apaga (`remover <usuario>`) contas.

São administradores o usuário de `ADMIN_USERNAME` e as contas listadas em `USUARIOS_ADMIN`.

## Desenvolvimento sem Docker (Linux/macOS)

Para trabalhar no código com recarga automática, rode a API e o *frontend* direto na máquina. É preciso ter Python 3.13, Node.js 20.19 ou mais novo e um PostgreSQL acessível. Copie `.env.example` para `.env` na raiz e preencha.

**API** (terminal 1):

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python scripts/import_xlsx.py            # opcional: planilhas em backend/data/xlsx/
uvicorn app.main:app --reload --port 8000
```

**Interface** (terminal 2):

```bash
cd frontend
npm ci
npm run dev                              # http://localhost:5173, com /api → localhost:8000
```

No Windows (PowerShell), ative o ambiente com `.venv\Scripts\Activate.ps1`; os demais comandos são iguais.

Para criar a primeira conta sem o admin de variável de ambiente: `python scripts/usuarios.py criar <usuario>`.
 
## Variáveis de ambiente
 
As configurações sensíveis da aplicação são lidas de um arquivo `.env`, nunca *hardcoded* no código-fonte. As principais variáveis incluem:
 
| Variável | Descrição |
|---|---|
| `DATABASE_URL` | URL de conexão com o PostgreSQL |
| `SECRET_KEY` | Chave usada para assinar os *tokens* JWT (algoritmo HS256) |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD_HASH` | Credenciais do usuário administrador padrão |
| `USUARIOS_ADMIN` | Contas do banco, separadas por vírgula, que também podem cadastrar usuários (opcional) |
| `ALLOWED_ORIGINS` | Origens permitidas pelo CORS (padrão: `localhost:3000`, `localhost:5173`) |
| `ULTIMA_ATUALIZACAO` | Data exibida como última atualização **só enquanto não houver carga registrada** na tabela `cargas` |
| `CARGA_AUTOR` | Nome gravado como autor da carga por `scripts/import_xlsx.py` (padrão: usuário do sistema) |
 
## Módulos do sistema
 
| Módulo | Descrição |
|---|---|
| **Home** | Indicadores-chave (KPIs) gerais da instituição, com navegação direta para os demais módulos |
| **Projetos PD&I** | Projetos de pesquisa, desenvolvimento e inovação cadastrados na UFPI |
| **Projetos FINEP** | Projetos financiados especificamente pela Financiadora de Estudos e Projetos (FINEP) |
| **Produção Intelectual** | Patentes, *softwares*, marcas e desenhos industriais registrados |
| **Bolsistas** | Bolsistas de produtividade em pesquisa do CNPq e da UFPI |
| **Núcleos de Pesquisa** | Núcleos de pesquisa institucionais, ativos e inativos |
| **Grupos de Pesquisa** | Grupos de pesquisa certificados na base DGP/CNPq |
| **Empresas Incubadas** | Empresas em incubação e graduadas pela incubadora INBATE |
| **Pós-Graduação** | Programas de pós-graduação *stricto sensu*, com conceito CAPES |
| **Laboratórios** | Laboratórios cadastrados na base PNIPE/MCTI |
 
Cada módulo oferece:

- indicadores agregados (KPIs), com contagem animada;
- gráficos de distribuição (Recharts) que também filtram: clicar numa barra ou fatia liga ou desliga aquele valor no filtro da página;
- filtros de seleção múltipla, com *chips* dos filtros ativos, guardados no endereço da página (o link filtrado pode ser compartilhado);
- tabelas ordenáveis pelo cabeçalho, desenhadas em lotes de 100 linhas nas listas longas;
- exportação dos dados em CSV e dos gráficos em PNG;
- temas claro, escuro ou do sistema, navegação por teclado e respeito a `prefers-reduced-motion`.
 
## Testes
 
O projeto possui uma suíte automatizada de testes para ambas as camadas, seguindo a estratégia de pirâmide de testes (unitários na base, integração no topo).
 
### Backend
 
```bash
cd backend
pytest tests/ -v --cov=app
```
 
A suíte conta com 164 testes (unitários e de integração via SQLite), com 98% de cobertura de código. Para rodar sem PostgreSQL, use as mesmas variáveis do CI:

```bash
DATABASE_URL=sqlite:///./test.db SECRET_KEY=teste pytest
```
 
### Frontend
 
```bash
cd frontend
npm test            # Vitest
npm run lint        # ESLint: precisa terminar sem erros nem avisos
```
 
A suíte conta com 374 testes entre componentes, páginas, *hooks* e contextos globais: 372 aprovados e 2 ignorados (por incompatibilidade conhecida entre React 19 e Vitest 4), com 90% de cobertura de linhas.

## Integração contínua e implantação

- **CI (GitHub Actions):** a cada *pull request* para `main`, roda os testes do *backend* e, no *frontend*, o lint e os testes.
- **Frontend:** a Vercel publica cada *merge* na `main` e gera uma prévia por *pull request*. O `frontend/vercel.json` reescreve `/api/...` para a API na Render.
- **API:** a Render reimplanta a cada *merge* na `main`. Migrações novas do Alembic precisam ser aplicadas no banco de produção (Neon) com `alembic upgrade head`.
- **Fluxo de trabalho:** uma *branch* por item do quadro, com nome descritivo (`tipo/o-que-muda`), e PR sempre para `main`.
 
## Documentação da API
 
Com a aplicação em execução, a documentação interativa da API (gerada automaticamente pelo FastAPI a partir dos *schemas* Pydantic) fica disponível em:
 
```
http://localhost:8000/docs
```
 
## Estrutura do repositório
 
```
.
├── backend/
│   ├── app/
│   │   ├── main.py            # Inicialização da API e middlewares
│   │   ├── database.py        # Configuração da conexão com o PostgreSQL
│   │   ├── models.py          # Modelos ORM (SQLAlchemy)
│   │   ├── schemas.py         # Schemas de validação e serialização (Pydantic)
│   │   ├── auth.py            # Autenticação JWT
│   │   ├── dependencies.py    # Injeção de dependências (sessão de banco)
│   │   └── routers/           # Endpoints REST, um arquivo por domínio
│   ├── scripts/
│   │   ├── import_xlsx.py     # Script orquestrador da importação (registra a carga e o relatório)
│   │   ├── relatorio_qualidade.py  # Relatório de qualidade do banco atual
│   │   ├── usuarios.py        # Lista, cria e remove contas no banco
│   │   └── importers/         # Rotinas de importação por domínio
│   ├── data/xlsx/              # Planilhas de origem dos dados
│   ├── alembic/                # Migrações do banco de dados
│   └── tests/                  # Testes automatizados (pytest)
├── frontend/
│    └──src/
│      ├── pages/              # Páginas de cada módulo de domínio
│      ├── components/         # Componentes reutilizáveis (cards, tabelas, filtros, gráficos)
│      ├── context/            # Contextos globais (autenticação, tema)
│      ├── utils/              # Hooks (useFiltros, useBusca, useContagem) e funções de exibição
│      ├── tests/              # Testes automatizados (Vitest)
│      └── api/                # Cliente HTTP centralizado (Axios)
└── docker-compose.yml
```
 
---
 
Desenvolvido por **Émery Freitas Moriconi** como Trabalho de Conclusão de Curso — Bacharelado em Ciência da Computação, Universidade Federal do Piauí (UFPI). Mantido e ampliado pela equipe da PROPESQI/UFPI.
