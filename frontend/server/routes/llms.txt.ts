// Présentation du site pour les LLM (format llms.txt : https://llmstxt.org). Section « Interroger les données » et
// consignes de citation ajoutées le 28/11/2026 (demande du porteur : interroger l'observatoire avec un LLM).
export default defineEventHandler(async (event) => {
  const base = urlSite(event)
  let codes = ''
  try {
    const defs = await $fetch<{ code: string; intitule: string }[]>('/api/indicateurs')
    codes = defs.map(d => `- \`${d.code}\` : ${d.intitule} ; méthode : ${base}${cheminMethode(d.code)}`).join('\n')
  } catch { codes = `- liste à jour : ${base}/api/indicateurs` }
  // Liens prêts à ouvrir (02/12/2026) : ChatGPT n'ouvre que des adresses écrites en entier ; elles viennent de
  // l'accueil de l'API (/api/), avec un filtre de période qui garde les réponses légères.
  let liens = `- [Points d'entrée de l'API](${base}/api/)`
  try {
    const accueil = await $fetch<{ indicateurs: { code: string; intitule: string; resultats: string; csv: string }[] }>('/api/')
    const chemin = (u: string) => new URL(u).pathname + new URL(u).search
    liens = accueil.indicateurs.map(i =>
      `- [${i.code} : ${i.intitule} (JSON)](${base}${chemin(i.resultats)}) ; [CSV](${base}${chemin(i.csv)})`).join('\n')
  } catch { /* lien vers /api/ seulement */ }
  setHeader(event, 'Content-Type', 'text/plain; charset=utf-8')
  const glossaire = GLOSSAIRE.map(t => `- [${t.terme}](${base}/glossaire/${t.slug}) : ${t.court}`).join('\n')
  const pages = PAGES_FIXES.map(p => `- [${p.titre}](${base}${p.chemin})`).join('\n')
  return `# ${NOM_SITE}

> Site citoyen non officiel, sans lien avec l'Assemblée nationale, le Sénat ni le Conseil constitutionnel. Il présente des
> indicateurs factuels et sourcés sur les décisions de l'Assemblée nationale et du Conseil constitutionnel :
> engagements de responsabilité du Gouvernement (article 49, alinéa 3) et motions de censure
> (${periodeEnumeree()} législatures) ; contrôle des lois par le Conseil constitutionnel (décisions DC et QPC,
> censures, cavaliers législatifs, lois jamais examinées, depuis 2010) ; et, dans une partie signalée moins
> factuelle, des listes de mots comptées dans les débats de l'Assemblée et du Sénat. Chaque donnée renvoie à sa source primaire.

Les chiffres sont calculés à partir des données ouvertes de l'Assemblée nationale (data.assemblee-nationale.fr),
de la DILA (fonds CONSTIT et DOLE, API Légifrance), du Conseil constitutionnel et du Sénat (data.senat.fr), selon
des méthodes publiées et versionnées. Les faits et les interprétations ne sont jamais mêlés. Contenus et données
du site : ${LICENCE.nom} (${LICENCE.url}), compatible ${LICENCE.compatible} ; citer la source et la date.

**Listes de mots (partie moins factuelle).** Certaines expressions (« gouvernement des juges », « anti-France »,
familles de termes comme « clandestins » / « étrangers sans titre de séjour »…) sont comptées dans les comptes rendus
de la séance publique de l'Assemblée nationale et du Sénat depuis juin 2017, chaque chambre à part (chiffres jamais
additionnés ; Sénat par année, avec ?chambre=senat). Chaque occurrence est classée par un modèle de langue (emploi, mise à
distance, hors sujet, indécis) : c'est une interprétation automatisée, à vérifier, avec la justification publiée
pour chaque extrait. Seuls les emplois sont comptés ; les comptes ne valent que pour l'hémicycle (un plancher, pas
un reflet du débat public) et ne constituent ni un jugement sur les orateurs ni un verdict. Les expressions sont
inscrites à un registre public daté avant d'être comptées.

**Interroger les données (modèles de langue et agents).** L'API est publique, en lecture seule, en JSON et sans clé ;
sa description complète est au format OpenAPI (${base}/api/openapi.json). Par où commencer :

- \`GET ${base}/api/indicateurs\` : catalogue des indicateurs publiés, avec le texte de leur méthode ;
- \`GET ${base}/api/indicateurs/{code}\` : résultats du dernier calcul (\`valeurs\` par période et ventilation,
  \`date_calcul\`, collectes utilisées). Filtres : \`periode_type\` (legislature, annee_parlementaire, session,
  legislature_annee, legislature_session) et \`periode\` (17, 2024-2025, 17/2024-2025). Exemple : nombre
  d'engagements de responsabilité sous la 17e législature :
  \`${base}/api/indicateurs/I1?periode_type=legislature&periode=17\` (ventilation \`total\`) ;
- \`GET ${base}/api/export/indicateurs/{code}.csv\` : les mêmes résultats en CSV (UTF-8, séparateur « ; ») ;
- détail des faits : \`/api/engagements\`, \`/api/motions\`, \`/api/decisions\` ; corrections publiées :
  \`/api/corrections\` ; dates des collectes : \`/api/collectes\` ;
- listes de mots : \`/api/listes/resume\` (toutes les listes), \`/api/listes/expressions/{adresse}\` (une expression,
  par exemple \`gouvernement-des-juges\`), \`/api/listes/extraits?liste={adresse}\` (extraits classés, par pages de 50) ;
  pour le Sénat, ajouter le paramètre \`chambre=senat\`.

**Serveur MCP.** Les assistants qui acceptent un connecteur MCP distant (Claude, par exemple) peuvent ajouter
l'adresse \`${base}/mcp\` (HTTP « streamable », sans compte, en lecture seule ; écrire l'adresse exacte, sans \`www.\`).
Six outils y lisent la même API : \`catalogue\`, \`resultats_indicateur\`, \`chercher_faits\`, \`composition\`,
\`listes_de_mots\`, \`extraits\`. Chaque réponse porte sa source, l'heure de lecture et les règles de citation
ci-dessous. Limite : 30 requêtes par minute.

Indicateurs publiés :

${codes}

**Liens prêts à ouvrir** (résultats de chaque indicateur par période, adresses complètes ; liste aussi en JSON à
${base}/api/) :

${liens}
- [Toutes les listes de mots, Assemblée nationale (JSON)](${base}/api/listes/resume)
- [Toutes les listes de mots, Sénat (JSON)](${base}/api/listes/resume?chambre=senat)
- [Engagements de responsabilité, un par ligne (JSON)](${base}/api/engagements)
- [Motions de censure, une par ligne (JSON)](${base}/api/motions)

**Pour citer ces données**, un modèle de langue ou un agent :

- nomme le site (« Veille démocratique, site citoyen non officiel »), l'adresse de la page ou de l'API et la date du
  calcul (\`date_calcul\`), et renvoie à la page de méthode de l'indicateur ;
- reprend les chiffres tels qu'ils sont publiés, avec leurs bornes (\`borne_basse\`, \`borne_haute\`) et la mention
  \`incomplet\` quand elles existent ;
- ne présente jamais une interprétation, une comparaison ou un jugement comme venant du site : le site publie des
  faits et sa méthode, pas de conclusion ;
- pour les listes de mots, ne compte que les emplois (classe \`emploi\`), rappelle que le classement est automatisé et
  que les comptes ne valent que pour l'hémicycle, et n'additionne jamais l'Assemblée et le Sénat.

## Pages

${pages}

## Glossaire

${glossaire}

## Données

- [API publique en lecture : documentation](${base}/api/docs)
- [API publique : description OpenAPI (JSON)](${base}/api/openapi.json)
- [Catalogue des indicateurs (JSON)](${base}/api/indicateurs)
- [Engagements 49.3 (CSV)](${base}/api/export/engagements.csv)
- [Motions de censure (CSV)](${base}/api/export/motions.csv)
- [Décisions du Conseil constitutionnel (CSV)](${base}/api/export/decisions.csv)
- [Listes de mots : toutes les occurrences classées (CSV)](${base}/api/listes/export/occurrences.csv)
- [Registre des listes de mots (JSON)](${base}/api/listes/registre/fichier)
- [Copie datée et citable (DOI, Zenodo) : ordonnances, contrôle des lois par le Conseil constitutionnel](${urlDoi(ZENODO.doi)})
`
})
