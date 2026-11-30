import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  return {
    plugins: [tailwindcss(), react()],
    resolve: {
      alias: {
        // Generated Graftcode package (install command comes from Graftcode Vision).
        '@bcgx/graft': env.GRAFT_PACKAGE || '@graft/pypi-bcgx-services',
      },
    },
  }
})
