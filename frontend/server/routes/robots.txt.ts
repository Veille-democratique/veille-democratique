// robots.txt. Adresses à paramètres (filtres, pagination) interdites aux robots depuis le 25/11/2026 (décision du
// porteur) : GPTBot en demandait 55 000 combinaisons par jour pour un contenu déjà présent sur les pages sans filtre,
// qui restent explorées et référencées (sitemap sans paramètres, lien canonique sur chaque page).
// Exception du 28/11/2026 (décision du porteur) : les agents qui lisent à la demande d'un utilisateur (assistants
// d'IA) peuvent appeler l'API avec ses paramètres, ce que llms.txt et le skill du dépôt public leur proposent.
// Un groupe propre à un agent remplace le groupe général : il en reprend donc toutes les règles. La règle la plus
// longue l'emporte : « Allow: /api/ » passe devant « Disallow: /*? ».
const ASSISTANTS = ['ChatGPT-User', 'Claude-User', 'Perplexity-User']

export default defineEventHandler((event) => {
  setHeader(event, 'Content-Type', 'text/plain; charset=utf-8')
  const assistants = ASSISTANTS.map(a => `User-agent: ${a}`).join('\n')
  return `User-agent: *\nAllow: /\nDisallow: /admin/\nDisallow: /*?\n\n`
    + `${assistants}\nAllow: /\nAllow: /api/\nDisallow: /admin/\nDisallow: /*?\n\n`
    + `Sitemap: ${urlSite(event)}/sitemap.xml\n`
})
