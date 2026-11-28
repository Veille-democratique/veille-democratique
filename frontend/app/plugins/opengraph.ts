// Balises Open Graph (aperçus des liens sur les réseaux et messageries) : og:title et og:description repris du
// titre (avec le gabarit « · Veille démocratique (non officiel) ») et de la description de chaque page.
import { InferSeoMetaPlugin } from '@unhead/vue/plugins'

export default defineNuxtPlugin(() => {
  injectHead().use(InferSeoMetaPlugin())
})
