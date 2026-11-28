// Présentation du site pour les LLM (format llms.txt : https://llmstxt.org).
export default defineEventHandler((event) => {
  const base = urlSite(event)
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

## Pages

${pages}

## Glossaire

${glossaire}

## Données

- [API publique en lecture (OpenAPI)](${base}/api/docs)
- [Engagements 49.3 (CSV)](${base}/api/export/engagements.csv)
- [Motions de censure (CSV)](${base}/api/export/motions.csv)
- [Décisions du Conseil constitutionnel (CSV)](${base}/api/export/decisions.csv)
- [Listes de mots : toutes les occurrences classées (CSV)](${base}/api/listes/export/occurrences.csv)
- [Registre des listes de mots (JSON)](${base}/api/listes/registre/fichier)
`
})
