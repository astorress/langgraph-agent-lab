import js from '@eslint/js'
import eslintConfigPrettier from 'eslint-config-prettier'
import globals from 'globals'

export default [
  { ignores: ['node_modules/**', 'htmlcov/**', '.langgraph_api/**'] },
  js.configs.recommended,
  eslintConfigPrettier,
  {
    files: ['**/*.mjs', '**/*.js'],
    languageOptions: {
      ecmaVersion: 2022,
      sourceType: 'module',
      globals: {
        ...globals.node,
      },
    },
    rules: {
      'max-len': ['error', { code: 80 }],
      'no-unused-vars': 'warn',
      'no-var': 'error',
      'no-duplicate-imports': 'error',
      'no-unreachable': 'error',
    },
  },
]
