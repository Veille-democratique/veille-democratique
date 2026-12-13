// Sitemap : pages fixes et niveaux de drill-down (une URL par niveau).
import { PARAMETRE_SENAT, vueSenat } from '#shared/utils/chambre'
export default defineEventHandler(async (event) => {
  const base = urlSite(event)
  const chemins = PAGES_FIXES.map(p => p.chemin)
  chemins.push(...AVEC_METHODE.map(cheminMethode), '/methode/listes-de-mots')
  chemins.push('/glossaire', ...GLOSSAIRE.map(t => `/glossaire/${t.slug}`))
  for (const l of LEGISLATURES) {
    chemins.push(`/indicateurs/49-3/${l}`, `/indicateurs/motions-de-censure/${l}`, `/indicateurs/conseil-constitutionnel/${l}`)
  }
  // Droits et libertés (jalon 2) : listes des lois par législature, de la 13e (depuis 2010) à la 17e
  for (const l of ['13', '14', '15', '16', '17']) chemins.push(`/indicateurs/droits-et-libertes/${l}`, `/indicateurs/conseil-constitutionnel/cavaliers/${l}`)
  for (let a = 2010; a <= new Date().getFullYear(); a++) chemins.push(`/indicateurs/droits-et-libertes/lois-jamais-examinees/${a}`)
  for (const e of ['avant_1959', '1959_1974', '1974_2009', 'depuis_2010']) chemins.push(`/indicateurs/droits-et-libertes/censures-qpc-sans-controle-prealable/${e}`)
  try {
    const engagements = await $fetch<{ legislature: number; annee_parlementaire: string }[]>('/api/engagements')
    for (const cle of new Set(engagements.map(e => `${e.legislature}/${e.annee_parlementaire}`))) {
      chemins.push(`/indicateurs/49-3/${cle}`)
    }
    // Années du Conseil constitutionnel : celles de l'indicateur I3 (« 17/2024-2025 »), c'est-à-dire exactement
    // les pages du drill-down ; /api/decisions remonte aux 12e-14e législatures, hors période (pages 404,
    // revue du 06/11/2026)
    const themes = await $fetch<{ slug: string; lois: number }[]>('/api/themes')
    for (const t of themes) if (t.lois) chemins.push(`/themes/${t.slug}`)
    for (const [code, page] of [['I3', 'conseil-constitutionnel'], ['I2', 'motions-de-censure']]) {
      const r = await $fetch<{ valeurs: { periode: string }[] }>(`/api/indicateurs/${code}`, { query: { periode_type: 'legislature_annee' } })
      for (const cle of new Set(r.valeurs.map(v => v.periode))) {
        if (LEGISLATURES.includes(cle.split('/')[0]!)) chemins.push(`/indicateurs/${page}/${cle}`)
      }
    }
    // Cavaliers (C5) : années des 13e à 17e législatures où des lois ont été déférées
    const c5 = await $fetch<{ valeurs: { periode: string; ventilation: string; valeur: string }[] }>('/api/indicateurs/C5', { query: { periode_type: 'legislature_annee' } })
    for (const v of c5.valeurs) if (v.ventilation === 'lois_deferees' && Number(v.valeur) > 0) chemins.push(`/indicateurs/conseil-constitutionnel/cavaliers/${v.periode}`)
  } catch { /* API indisponible : pages fixes seulement */ }
  try {
    // Listes de mots (jalon 3) : une page par expression active du registre
    const registre = await $fetch<{ fiches: { slug: string | null }[] }>('/api/listes/registre')
    for (const s of new Set(registre.fiches.map(f => f.slug).filter(Boolean))) chemins.push(`/indicateurs/listes-de-mots/expressions/${s}`)
    // Une page par famille de termes (audit des pages Débats, 27/11/2026)
    const familles = await $fetch<{ familles: { slug: string }[] }>('/api/listes/familles')
    for (const f of familles.familles) chemins.push(`/indicateurs/listes-de-mots/familles/${f.slug}`)
  } catch { /* listes non importées : pages fixes seulement */ }
  // Données pour les assistants d'IA (02/12/2026) : ChatGPT gratuit n'a demandé ni llms.txt ni l'API (journal
  // d'accès) ; il semble n'ouvrir que ce que son moteur de recherche connaît. On déclare donc llms.txt, l'accueil
  // de l'API, sa description et les exports CSV, adresses sans paramètre (robots.txt écarte « /*? », sauf « ?chambre=senat » seul).
  chemins.push('/llms.txt', '/api/', '/api/openapi.json', '/api/export/engagements.csv', '/api/export/motions.csv',
    '/api/export/decisions.csv') // occurrences des listes de mots (15 Mo) : hors sitemap
  try {
    const accueil = await $fetch<{ indicateurs: { csv: string }[] }>('/api/')
    for (const i of accueil.indicateurs) chemins.push(new URL(i.csv).pathname)
  } catch { /* API indisponible : exports généraux seulement */ }
  // Vue Sénat des pages des listes de mots, indexée à part (décision du porteur du 06/12/2026)
  chemins.push(...chemins.filter(vueSenat).map(c => `${c}?${PARAMETRE_SENAT}`))
  setHeader(event, 'Content-Type', 'application/xml; charset=utf-8')
  const urls = chemins.map(c => `  <url><loc>${base}${c}</loc></url>`).join('\n')
  return `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>\n`
})
