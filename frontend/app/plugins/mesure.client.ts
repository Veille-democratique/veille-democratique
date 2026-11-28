// Mesure d'audience sans cookie (25/11/2026), par le Matomo installé sur le même serveur.
// Le script et l'envoi passent par /mesure/ (vhost Apache) : aucune ressource tierce, CSP inchangée ('self').
// Côté Matomo : adresse IP tronquée de deux octets, suivi forcé sans cookie, « Ne pas suivre » respecté,
// données brutes supprimées au-delà de 13 mois. Le visiteur peut refuser la mesure (page Données personnelles).
// Seulement sur le site en ligne : jamais en local, en test ni depuis une autre adresse.
import { mesureRefusee } from '~/utils/mesure'

const HOTE = 'veille-democratique.fr'
const SITE = '1'

export default defineNuxtPlugin((nuxtApp) => {
  if (location.hostname !== HOTE || mesureRefusee()) return

  const w = window as unknown as { _paq?: unknown[][] }
  const paq = (w._paq = w._paq ?? [])
  paq.push(['disableCookies'], ['setTrackerUrl', '/mesure/matomo.php'], ['setSiteId', SITE], ['enableLinkTracking'])

  // Application à page unique : une page vue par adresse affichée, titre lu après la mise à jour de l'en-tête.
  let derniere = ''
  const compter = () => {
    setTimeout(() => {
      if (location.href === derniere || mesureRefusee()) return
      if (derniere) paq.push(['setReferrerUrl', derniere])
      paq.push(['setCustomUrl', location.href], ['setDocumentTitle', document.title], ['trackPageView'])
      derniere = location.href
    }, 0)
  }
  nuxtApp.hook('app:mounted', compter)
  nuxtApp.hook('page:finish', compter)

  const script = document.createElement('script')
  script.src = '/mesure/matomo.js'
  script.async = true
  document.head.appendChild(script)
})
