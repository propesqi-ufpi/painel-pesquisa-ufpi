import js from '@eslint/js'
import globals from 'globals'
import reactHooks from 'eslint-plugin-react-hooks'
import reactRefresh from 'eslint-plugin-react-refresh'
import { defineConfig, globalIgnores } from 'eslint/config'

export default defineConfig([
  globalIgnores(['dist', 'coverage']),
  {
    files: ['**/*.{js,jsx}'],
    extends: [
      js.configs.recommended,
      reactHooks.configs.flat.recommended,
      reactRefresh.configs.vite,
    ],
    languageOptions: {
      globals: globals.browser,
      parserOptions: { ecmaFeatures: { jsx: true } },
    },
    rules: {
      // Temporário (INF-06): os 17 casos são o `setLoading(true)` no começo dos
      // efeitos de busca das páginas. A correção mexe nos mesmos efeitos que o
      // PR do useFiltros (TAB-04), então vem num PR seguinte; até lá, aviso.
      'react-hooks/set-state-in-effect': 'warn',
      // `_` marca de propósito o que se descarta numa desestruturação.
      'no-unused-vars': ['error', { varsIgnorePattern: '^_', argsIgnorePattern: '^_' }],
      // Os contextos exportam o provider junto com o hook que o lê.
      'react-refresh/only-export-components': [
        'error',
        { allowConstantExport: true, allowExportNames: ['useAuth', 'useTheme', 'useEhEscuro'] },
      ],
    },
  },
  {
    // Testes rodam no Vitest com `globals: true` (vite.config.js).
    files: ['src/tests/**/*.{js,jsx}'],
    languageOptions: {
      globals: { ...globals.browser, ...globals.vitest, ...globals.node },
    },
  },
  {
    files: ['*.config.js'],
    languageOptions: { globals: globals.node },
  },
])
