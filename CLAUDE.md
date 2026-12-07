# CLAUDE.md

Guidance for Claude Code (claude.ai/code) when working in this repository.

## Project overview

**Painel de Pesquisa e Inovação** — the research and innovation dashboard of PROPESQI/UFPI (a Brazilian university). Excel spreadsheets are imported into PostgreSQL, a FastAPI backend exposes an authenticated REST API, and a React SPA renders KPIs, interactive charts, filters and tables for ten domains (PD&I projects, FINEP, intellectual property, research fellows, research centers, research groups, incubated companies, graduate programs, laboratories, plus the home overview).

- Team repo: `propesqi-ufpi/painel-pesquisa-ufpi` (fork of `emerymoriconi/painel-pesquisa-ufpi`).
- Board: https://github.com/orgs/propesqi-ufpi/projects/1 — every change maps to an item code (e.g. `TAB-04`, `INF-05`).
- Production: https://painel-propesqi-ufpi.vercel.app (Vercel) → API on Render → Neon PostgreSQL. `painel-pesquisa-ufpi.vercel.app` is an old, separate deploy (see INF-02); do not treat it as production.

## Conventions

- One branch per board item, named `tipo/o-que-muda` in Portuguese (e.g. `funcionalidade/filtros-no-endereco`, `seguranca/cadastro-so-por-admin`). The item code goes in the PR title, not the branch name.
- PRs always target `main`; never stack PRs on other feature branches.
- **No AI attribution** in commits, PRs, issues or comments: no `Co-Authored-By: Claude`, no `Claude-Session:`, no "Generated with Claude Code".
- Code, comments, UI text and commit messages are in Portuguese (pt-BR).

## Backend (`backend/`)

Stack: FastAPI + Uvicorn, SQLAlchemy 2.x (sync sessions), Alembic, Pydantic v2 (`model_config = {"from_attributes": True}`), PostgreSQL via `psycopg2-binary`, pandas + openpyxl for imports, python-jose (JWT) + passlib (bcrypt).

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000            # docs at http://localhost:8000/docs
```

`DATABASE_URL` and `SECRET_KEY` are required (read from `.env` at the repo root; see `.env.example`).

Tests run on SQLite, no PostgreSQL needed:

```bash
DATABASE_URL=sqlite:///./test.db SECRET_KEY=teste pytest           # all
DATABASE_URL=sqlite:///./test.db SECRET_KEY=teste pytest tests/test_auth.py
```

### Layout

```
app/
  main.py          # app, CORS, no-cache middleware, router registration, /health (GET/HEAD)
  database.py      # engine, SessionLocal, Base
  models.py        # ORM models (12 tables)
  schemas.py       # Pydantic output schemas
  auth.py          # JWT, bcrypt, admin rules (exigir_admin, eh_admin)
  filtros.py       # em_lista (case/space-insensitive exact match), juntar_variantes (chart grouping)
  dependencies.py  # get_db, verificar_autenticacao
  routers/         # one per domain: /kpis, /filtros, chart aggregations, list, detail
scripts/
  import_xlsx.py   # runs every importer, then records a row in `cargas`
  importers/       # one per domain; normalizar_colunas() normalizes headers
  usuarios.py      # listar | criar <usuario> | remover <usuario>
  relatorio_qualidade.py  # quality report of the current database (--json for full)
```

### Key design decisions

- **Auth:** every data route requires a JWT. There is no self sign-up: `POST /auth/cadastro` requires an admin (the `ADMIN_USERNAME` env user or accounts listed in `USUARIOS_ADMIN`). `/auth/me` returns `admin`.
- **Filters:** multi-select params are lists; `em_lista()` matches whole values ignoring case and surrounding spaces ("CT" never matches "CTT"). Each `/filtros` endpoint computes the options of a field excluding that field's own filter (cross-filtering). The frontend calls each chart endpoint without that chart's own filter (`semChave`), so the chart keeps showing all categories with the selected ones highlighted.
- **Charts** group with `juntar_variantes()`, so "CT" and " ct " become one bar. Stored data is never rewritten for display.
- **Last update date** comes from the most recent row in `cargas` (author from `CARGA_AUTOR` or the OS user), shown in Teresina time (UTC-3). `ULTIMA_ATUALIZACAO` is only a fallback while no load is recorded or the table is missing.
- **Model vs table naming:** some classes differ from table names (`ProducaoAnual` → `metricas_producao_anual`, `VitrineProducao` → `propriedades_intelectuais_detalhado`). Always check `__tablename__`.
- **Importers:** when mapping a new sheet, print the normalized column names first to see which keys to use. Missing files are skipped and not counted in the load. Each importer builds rows through `processar()` and returns `Relatorio` objects (read / inserted / discarded rows with the Excel line and reason); required fields use `obrigatorio()` / `obrigatorio_int()` so an empty cell discards the row instead of storing "nan".
- **Load quality report** (`app/qualidade.py`): after importing, `avaliar_carga()` checks the stored data (empty columns, Excel errors, repeated titles, spelling variants, ambiguous names, drop vs previous load) and the result is saved in `cargas.relatorio`. Admins read it at `/cargas` and `/cargas/ultima/qualidade`; `scripts/relatorio_qualidade.py` prints it for the current database. It never blocks a load.
- **Migrations:** after model changes, `alembic revision --autogenerate -m "..."`, review the file, and remember production (Neon) needs `alembic upgrade head` after the merge.

## Frontend (`frontend/`)

Stack: React 19, Vite 8, Tailwind CSS 3.4, React Router 7, Axios, Recharts 3, Vitest + React Testing Library, ESLint (flat config). Node 20.19+.

```bash
cd frontend
npm ci
npm run dev      # http://localhost:5173, proxies /api → http://localhost:8000
npm test         # Vitest
npm run lint     # must finish with zero errors and zero warnings (CI enforces it)
npm run build
```

### Layout

```
src/
  api/index.js       # Axios client; token from localStorage; 401 → /login
  context/           # AuthContext (login/logout), ThemeContext (light/dark/system)
  pages/             # one page per domain, plus Login and Cadastro (admin only)
  components/        # Layout, Sidebar, Header, TabelaPaginada, FiltroSelect, ChipsFiltros,
                     # CardMetrica, NumeroAnimado, graficos/ (BarrasHorizontais, Rosca, ...)
  utils/             # useFiltros, useBusca, useContagem, ordenacao, exibicao, numeros, ...
  tests/             # mirrors src/; setup.js mocks matchMedia (reduced motion), ResizeObserver
```

### Page pattern

Every domain page follows the same shape:

1. `const FILTROS = { campo_da_api: 'lista' | 'texto' }` at module level.
2. `useFiltros(FILTROS)` keeps filters in the URL query string and returns `campo(chave)` → `[valor, alterar]`, `ativos` (stable identity, API-ready) and `limpar()`.
3. `useBusca(() => getAlgo(ativos), ativos, inicial)` → `[dados, carregando]`. Never call `setState` synchronously inside `useEffect` (`react-hooks/set-state-in-effect` is an error); late responses for old filters are discarded.
4. Charts receive `selecionados` and `onAlternar` so clicking a bar/slice toggles the filter (`utils/filtroCruzado.js`).
5. `TabelaPaginada` sorts by header click (`aria-sort`), clamps long text (`longo: true` columns) and renders long lists in batches of 100 rows.

### UI rules

- Display cleanup (nulls, Excel errors, names split by `;`) lives in `utils/exibicao.js`; the raw value still goes to the API.
- Numbers use pt-BR formatting via `utils/numeros.js`.
- Accessibility: WCAG 2.1 AA in both themes (axe-clean), visible focus, "Pular para o conteúdo" skip link, filter buttons announce "Rótulo: valor", animations respect `prefers-reduced-motion`.

## CI and deploy

- `.github/workflows/ci.yml`: backend pytest; frontend lint + tests. Runs on PRs to `main`.
- `.github/workflows/manter-api-acordada.yml`: pings `/health` every 10 min on weekdays 7h–18h50 (Teresina) so the Render free tier does not sleep.
- Vercel deploys `main` and creates preview deploys per PR; `frontend/vercel.json` rewrites `/api/*` to Render.
