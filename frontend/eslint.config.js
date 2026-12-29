// The SonarQube rules on your own computer: `npm run lint:sonar`, part of `npm run check`.
// The pipeline stops on one new SonarQube issue, so find it here before the push. Oxlint
// (`npm run lint`) stays the linter for everything else.
import globals from 'globals'
import sonarjs from 'eslint-plugin-sonarjs'
import tseslint from 'typescript-eslint'

export default [
  {
    files: ['**/*.{js,jsx}'],
    languageOptions: {
      globals: globals.browser,
      parser: tseslint.parser,
      parserOptions: {
        ecmaFeatures: { jsx: true },
        project: './tsconfig.lint.json',
        tsconfigRootDir: import.meta.dirname,
      },
    },
    plugins: { sonarjs, typescript: tseslint.plugin },
    rules: {
      ...sonarjs.configs.recommended.rules,
      // SonarQube S9383
      'typescript/no-floating-promises': 'error',
      // SonarQube does not report these two in JavaScript: useState(null) looks always null
      'sonarjs/different-types-comparison': 'off',
      'sonarjs/null-dereference': 'off',
    },
  },
]
