// Content-Security-Policy calculée pour chaque page envoyée (étape 16) ; règles dans server/utils/csp.ts.
import { politique } from '../utils/csp'

export default defineNitroPlugin((nitroApp) => {
  if (process.env.NODE_ENV !== 'production') return
  nitroApp.hooks.hook('render:response', (reponse) => {
    if (typeof reponse.body === 'string' && reponse.body.includes('<html')) {
      reponse.headers = { ...reponse.headers, 'content-security-policy': politique(reponse.body, console.warn) }
    }
  })
})
