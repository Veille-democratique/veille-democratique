// Défilement lors des changements de page (retour du porteur du 04/11/2026) : dans un même indicateur, un
// drill-down (clic sur le graphique) ou un drill-up (flèche « remonter », fil d'Ariane) garde la position de
// lecture au lieu de remonter tout en haut de la page. Ailleurs : retour en haut ; ancre : défilement vers elle ;
// bouton « précédent » du navigateur : position mémorisée.
import type { RouterConfig } from '@nuxt/schema'

const rubrique = (chemin: string) => chemin.split('/').slice(0, 3).join('/') // ex. /indicateurs/49-3
// Pages d'une rubrique qui ne sont pas un niveau de drill-down : retour en haut (05/11/2026). Jalon 2 : un clic
// sur un graphique ouvre une liste de lois, pas le même graphique au niveau suivant ; on arrive en haut de la
// liste, filtres et premières lois visibles (retour du porteur du 14/11/2026)
const horsDrill = (chemin: string) => chemin.endsWith('/autres-decisions')
  || chemin.startsWith('/indicateurs/droits-et-libertes') || chemin.startsWith('/indicateurs/conseil-constitutionnel/cavaliers')
  // Listes de mots : pages distinctes (liste, fiche d'expression), pas des niveaux de drill-down (relecture du 20/11/2026)
  || chemin.startsWith('/indicateurs/listes-de-mots')

export default <RouterConfig>{
  scrollBehavior(to, from, positionMemorisee) {
    // Même page, seuls les paramètres changent (date ou groupe de la page Composition) : on ne bouge pas
    if (to.path === from.path && !to.hash && !positionMemorisee) return false
    if (to.path.startsWith('/indicateurs/') && rubrique(to.path) === rubrique(from.path)
      && !horsDrill(to.path) && !horsDrill(from.path) && !to.hash && !positionMemorisee) {
      return false
    }
    const cible = positionMemorisee ?? (to.hash ? { el: to.hash } : { top: 0 })
    // Même page, ancre et paramètres (filtres des extraits L7, relecture du 20/11/2026) : pas de changement de
    // page, donc pas de « page:finish » ; on défile vers l'ancre une fois le rendu fait
    if (to.path === from.path && to.hash && !positionMemorisee) {
      return new Promise(resolve => requestAnimationFrame(() => resolve(cible)))
    }
    // Comme Nuxt par défaut : attendre que la nouvelle page soit affichée, sinon la position est appliquée à une
    // page encore vide (et ramenée en haut)
    const nuxtApp = useNuxtApp()
    return new Promise(resolve => nuxtApp.hooks.hookOnce('page:finish', () => { requestAnimationFrame(() => resolve(cible)) }))
  },
}
