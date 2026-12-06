// robots.txt. Adresses à paramètres (filtres, pagination) interdites aux robots depuis le 25/11/2026 (décision du
// porteur) : GPTBot en demandait 55 000 combinaisons par jour pour un contenu déjà présent sur les pages sans filtre,
// qui restent explorées et référencées (sitemap sans paramètres, lien canonique sur chaque page).
// Exception du 06/12/2026 (décision du porteur) : la vue Sénat (« ?chambre= » en premier paramètre) est ouverte à
// tous les robots, indexation comprise ; canonique et sitemap la déclarent (shared/utils/chambre.ts). La règle la plus
// longue l'emporte : « Allow: /*?chambre= » passe devant « Disallow: /*? ».
// Agents qui lisent à la demande d'un utilisateur (assistants d'IA) : API ouverte le 28/11/2026, toutes les adresses
// à paramètres le 06/12/2026 (décision du porteur, après le refus de la vue Sénat à Claude-User) ; ils ne lisent
// que ce qu'on leur demande. Un groupe propre à un agent remplace le groupe général : il en reprend donc les règles.
const ASSISTANTS = ['ChatGPT-User', 'Claude-User', 'Perplexity-User']

export default defineEventHandler((event) => {
  setHeader(event, 'Content-Type', 'text/plain; charset=utf-8')
  const assistants = ASSISTANTS.map(a => `User-agent: ${a}`).join('\n')
  return `User-agent: *\nAllow: /\nAllow: /*?chambre=\nDisallow: /admin/\nDisallow: /*?\n\n`
    + `${assistants}\nAllow: /\nDisallow: /admin/\n\n`
    + `Sitemap: ${urlSite(event)}/sitemap.xml\n`
})
