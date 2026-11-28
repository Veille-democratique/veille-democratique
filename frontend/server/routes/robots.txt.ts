// robots.txt. Adresses à paramètres (filtres, pagination) interdites aux robots depuis le 25/11/2026 (décision du
// porteur) : GPTBot en demandait 55 000 combinaisons par jour pour un contenu déjà présent sur les pages sans filtre,
// qui restent explorées et référencées (sitemap sans paramètres, lien canonique sur chaque page).
export default defineEventHandler((event) => {
  setHeader(event, 'Content-Type', 'text/plain; charset=utf-8')
  return `User-agent: *\nAllow: /\nDisallow: /admin/\nDisallow: /*?\n\nSitemap: ${urlSite(event)}/sitemap.xml\n`
})
