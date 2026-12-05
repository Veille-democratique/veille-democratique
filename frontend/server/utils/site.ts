// Pages publiques du site (sitemap, llms.txt).
import type { H3Event } from 'h3'

export const PAGES_FIXES = [
  { chemin: '/', titre: 'Accueil' },
  { chemin: '/synthese', titre: "Vue d'ensemble : ce que mesure chaque indicateur, et ce qu'il ne mesure pas" },
  // Rubriques du menu (jalon 4)
  { chemin: '/gouvernement-et-parlement', titre: 'Gouvernement et Parlement' },
  { chemin: '/conseil-constitutionnel', titre: 'Conseil constitutionnel' },
  { chemin: '/debats', titre: "Débats : expressions comptées dans les débats de l'Assemblée nationale et du Sénat" },
  { chemin: '/comprendre', titre: 'Comprendre : à propos, méthode, glossaire, sources, données' },
  { chemin: '/a-propos', titre: 'À propos' },
  { chemin: '/comprendre/comment-lire-les-chiffres', titre: 'Comment lire les chiffres' },
  { chemin: '/comprendre/historique-des-methodes', titre: 'Historique des méthodes' },
  { chemin: '/indicateurs/49-3', titre: 'Engagements de responsabilité du Gouvernement (article 49, alinéa 3)' },
  { chemin: '/indicateurs/motions-de-censure', titre: 'Motions de censure' },
  { chemin: '/indicateurs/ordonnances', titre: "Ordonnances de l'article 38 de la Constitution, ratification et lois d'habilitation" },
  { chemin: '/indicateurs/article-44', titre: "Article 44 de la Constitution : amendements écartés et vote bloqué à l'Assemblée nationale, liste des recours" },
  { chemin: '/indicateurs/procedure-acceleree', titre: 'Lois adoptées en procédure accélérée, par législature, et liste des lois' },
  { chemin: '/indicateurs/regimes-exception', titre: "Régimes d'exception : état d'urgence et état d'urgence sanitaire depuis 1990" },
  { chemin: '/indicateurs/dissolutions', titre: "Dissolutions d'associations et de groupements de fait par décret, et recours devant le Conseil d'État" },
  { chemin: '/indicateurs/conseil-constitutionnel', titre: 'Contrôle des lois avant leur promulgation (Conseil constitutionnel)' },
  { chemin: '/indicateurs/droits-et-libertes', titre: 'Lois censurées pour atteinte aux droits et libertés' },
  { chemin: '/indicateurs/droits-et-libertes/familles', titre: 'Lois censurées au fond, par famille de normes' },
  { chemin: '/indicateurs/droits-et-libertes/lois-jamais-examinees', titre: 'Lois jamais examinées par le Conseil constitutionnel' },
  { chemin: '/indicateurs/droits-et-libertes/censures-qpc-sans-controle-prealable', titre: 'Lois censurées sans contrôle préalable (QPC)' },
  { chemin: '/indicateurs/conseil-constitutionnel/cavaliers', titre: "Articles censurés parce qu'ils n'avaient pas leur place dans la loi (cavaliers, entonnoir)" },
  { chemin: '/indicateurs/conseil-constitutionnel/autres-decisions', titre: 'Autres décisions du Conseil constitutionnel : traités et règlements des assemblées' },
  { chemin: '/themes', titre: 'Thèmes des lois (attribués par le Sénat)' },
  // Jalon 3, listes de mots (en ligne le 21/11/2026) : partie signalée moins factuelle
  { chemin: '/indicateurs/listes-de-mots/familles', titre: 'Familles de termes concurrents pour nommer un même sujet' },
  { chemin: '/indicateurs/listes-de-mots/disqualifier-les-arbitres', titre: 'Disqualifier les arbitres' },
  { chemin: '/indicateurs/listes-de-mots/hors-de-la-communaute-politique', titre: 'Placer un adversaire hors de la communauté politique' },
  { chemin: '/indicateurs/listes-de-mots/cadres-de-la-guerre-et-de-l-exception', titre: "Cadres de la guerre et de l'exception" },
  { chemin: '/indicateurs/listes-de-mots/reception', titre: 'Réception en séance : applaudissements et protestations après les expressions comptées' },
  { chemin: '/indicateurs/listes-de-mots/registre', titre: 'Registre des listes de mots' },
  { chemin: '/indicateurs/listes-de-mots/proposer', titre: 'Proposer un mot pour les listes de mots' },
  { chemin: '/methodologie/listes-de-mots', titre: 'Listes de mots : méthode, fiabilité et limites' },
  { chemin: '/composition', titre: "Composition de l'Assemblée nationale, du Sénat et du Conseil constitutionnel" },
  { chemin: '/methodologie', titre: 'Méthodologie' },
  { chemin: '/methodologie/droits-et-libertes', titre: 'Droits et libertés : ce qui est mesuré et comment' },
  { chemin: '/sources-et-corrections', titre: 'Sources et corrections' },
  { chemin: '/donnees', titre: 'Données et API' },
  { chemin: '/credits', titre: 'Crédits' },
  { chemin: '/mentions-legales', titre: 'Mentions légales' },
  { chemin: '/donnees-personnelles', titre: 'Données personnelles' },
]

export const urlSite = (event: H3Event) => String(useRuntimeConfig(event).public.siteUrl).replace(/\/$/, '')
