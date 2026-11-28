import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vitest/config'

// Alias #shared de Nuxt 4, pour que les tests importent les mêmes modules que le site
export default defineConfig({
  resolve: { alias: { '#shared': fileURLToPath(new URL('./shared', import.meta.url)) } },
  test: { include: ['tests/**/*.test.ts'] },
})
