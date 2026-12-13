import { PARAMETRE_SENAT } from './chambre'

// robots.txt. Adresses à paramètres (filtres, pagination) interdites aux robots depuis le 25/11/2026 (décision du
// porteur) : GPTBot en demandait 55 000 combinaisons par jour pour un contenu déjà présent sur les pages sans filtre,
// qui restent explorées et référencées (sitemap sans paramètres, lien canonique sur chaque page).
// Exception du 06/12/2026 (décision du porteur) : la vue Sénat est ouverte à tous les robots, indexation comprise ;
// canonique et sitemap la déclarent (shared/utils/chambre.ts). La règle la plus longue l'emporte : l'« Allow » de la
// vue Sénat passe devant « Disallow: /*? ». Depuis le 13/12/2026, il se termine par « $ » : seule l'adresse exacte
// « ?chambre=senat » est ouverte. Sans lui, toute adresse commençant par « ?chambre= » passait, filtres compris
// (Search Console : « …?chambre=senat&classe=emploi&annee=2026&…&page=2 » explorée le 08/12/2026).
// Agents qui lisent à la demande d'un utilisateur (assistants d'IA) : API ouverte le 28/11/2026, toutes les adresses
// à paramètres le 06/12/2026 (décision du porteur, après le refus de la vue Sénat à Claude-User) ; ils ne lisent
// que ce qu'on leur demande. Un groupe propre à un agent remplace le groupe général : il en reprend donc les règles.
export const ASSISTANTS = ['ChatGPT-User', 'Claude-User', 'Perplexity-User']

/** Texte de robots.txt pour le site d'adresse `site` (sans barre finale). */
export const texteRobots = (site: string) =>
  `User-agent: *\nAllow: /\nAllow: /*?${PARAMETRE_SENAT}$\nDisallow: /admin/\nDisallow: /*?\n\n`
  + `${ASSISTANTS.map(a => `User-agent: ${a}`).join('\n')}\nAllow: /\nDisallow: /admin/\n\n`
  + `Sitemap: ${site}/sitemap.xml\n`
