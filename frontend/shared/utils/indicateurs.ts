// Codes publics des indicateurs (jalon 4, décision du porteur du 22/11/2026 ; docs/jalon4/etude-et-plan.md, § 3.4).
// Lettre = rubrique du menu : G (Gouvernement et Parlement), C (Conseil constitutionnel), D (Débats), R (Regards
// extérieurs, décision du porteur du 18/12/2026).
// Majuscule : l'indicateur a sa propre page ; minuscule : il n'a pas de page et sert dans d'autres pages.
// `ancien` = code de travail, gardé dans le dépôt, l'API, les exports et les définitions datées ; il n'apparaît
// sur le site que dans la page « Historique des méthodes » (table de correspondance), jamais ailleurs.

export type Rubrique = 'G' | 'C' | 'D' | 'R'

export interface Indicateur {
  code: string
  rubrique: Rubrique
  nom: string
  /** Page de l'indicateur ; null pour un indicateur sans page (code en minuscule). */
  page: string | null
  /** Code de travail d'origine (null si l'indicateur n'en avait pas). */
  ancien: string | null
  /** Ce que mesure l'indicateur, en une phrase (pages de rubrique). */
  resume: string
  /** Autres rubriques où la page figure aussi (demande du porteur du 22/11/2026 : Composition dans G et C), avec
   * l'adresse (ancre) et la phrase propres à cette rubrique. Le code reste celui de la rubrique principale. */
  aussi?: Partial<Record<Rubrique, { nom: string; page: string; resume: string }>>
}

/** Indicateurs présentés dans une rubrique, avec le nom, l'adresse et la phrase propres à cette rubrique :
 * ceux de la rubrique d'abord, puis ceux qui y figurent aussi. */
export const indicateursDeRubrique = (r: Rubrique) => [
  ...INDICATEURS.filter(i => i.rubrique === r && i.page).map(i => ({ code: i.code, nom: i.nom, page: i.page!, resume: i.resume })),
  ...INDICATEURS.filter(i => i.aussi?.[r]).map(i => ({ code: i.code, ...i.aussi![r]! })),
]

export const RUBRIQUES: Record<Rubrique, string> = {
  G: 'Gouvernement et Parlement',
  C: 'Conseil constitutionnel',
  D: 'Débats',
  R: 'Regards extérieurs',
}

/** Entrées du menu principal (§ 3.1) : la synthèse (première entrée, décision du porteur du 29/11/2026), quatre
 * rubriques d'indicateurs et « Comprendre ». Les thèmes passent sous la synthèse et « Regards extérieurs » prend leur
 * place (décision du porteur du 18/12/2026) ; l'adresse /themes ne change pas. */
export interface EntreeMenu { cle: Rubrique | 'S' | 'X'; libelle: string; chemin: string; question: string }
export const MENU: readonly EntreeMenu[] = [
  { cle: 'S', libelle: 'Synthèse', chemin: '/synthese', question: 'Que mesure chaque indicateur, et que ne mesure-t-il pas\u00a0?' },
  { cle: 'G', libelle: RUBRIQUES.G, chemin: '/gouvernement-et-parlement',
    question: "Comment le Gouvernement fait-il adopter ses textes, et comment l'Assemblée le contrôle-t-elle ?" },
  { cle: 'C', libelle: RUBRIQUES.C, chemin: '/conseil-constitutionnel', question: 'Les lois respectent-elles la Constitution ?' },
  { cle: 'D', libelle: RUBRIQUES.D, chemin: '/debats', question: "Quels mots entrent dans l'hémicycle, et qui les emploie ?" },
  { cle: 'R', libelle: RUBRIQUES.R, chemin: '/regards-exterieurs', question: 'Que disent de la France les institutions qui la contrôlent de l’extérieur\u00a0?' },
  { cle: 'X', libelle: 'Comprendre', chemin: '/comprendre', question: 'Qui fait ce site, comment, et comment vérifier ?' },
]

// Préfixes d'adresse rattachés à chaque entrée du menu (entrée active) ; le plus long préfixe l'emporte.
const PREFIXES: readonly [string, EntreeMenu['cle']][] = [
  ['/synthese', 'S'], ['/registre-des-actes', 'S'], ['/themes', 'S'],
  ['/gouvernement-et-parlement', 'G'], ['/indicateurs/49-3', 'G'], ['/indicateurs/dissolutions', 'G'], ['/indicateurs/ordonnances', 'G'], ['/indicateurs/procedure-acceleree', 'G'], ['/indicateurs/article-44', 'G'], ['/indicateurs/regimes-exception', 'G'], ['/indicateurs/motions-de-censure', 'G'], ['/composition', 'G'],
  ['/conseil-constitutionnel', 'C'], ['/indicateurs/conseil-constitutionnel', 'C'], ['/indicateurs/droits-et-libertes', 'C'],
  ['/regards-exterieurs', 'R'], ['/indicateurs/cedh', 'R'],
  ['/debats', 'D'], ['/indicateurs/listes-de-mots', 'D'],
  ['/comprendre', 'X'], ['/a-propos', 'X'], ['/methodologie', 'X'], ['/methode', 'X'], ['/glossaire', 'X'], ['/donnees', 'X'],
  ['/sources-et-corrections', 'X'], ['/credits', 'X'], ['/mentions-legales', 'X'], ['/donnees-personnelles', 'X'],
  ['/questions-frequentes', 'X'], ['/ligne-editoriale', 'X'], ['/citer', 'X'], ['/contribuer', 'X'], ['/presse', 'X'], ['/chiffres-cles', 'X'],
]

/** Entrée du menu dont relève une adresse (null pour l'accueil). */
export function entreeDuChemin(chemin: string): EntreeMenu['cle'] | null {
  let meilleur: [string, EntreeMenu['cle']] | null = null
  for (const p of PREFIXES) {
    const [prefixe] = p
    if ((chemin === prefixe || chemin.startsWith(`${prefixe}/`)) && (!meilleur || prefixe.length > meilleur[0].length)) meilleur = p
  }
  return meilleur?.[1] ?? null
}

export const INDICATEURS: readonly Indicateur[] = [
  { code: 'G1', rubrique: 'G', nom: 'Engagements de responsabilité (49.3)', page: '/indicateurs/49-3', ancien: 'I1', resume: "Nombre de fois où le Gouvernement a engagé sa responsabilité pour faire adopter un texte sans vote (article 49, alinéa 3, de la Constitution)." },
  { code: 'G2', rubrique: 'G', nom: 'Motions de censure', page: '/indicateurs/motions-de-censure', ancien: 'I2', resume: "Motions de censure déposées par les députés pour renverser le Gouvernement, et leur résultat." },
  { code: 'G3', rubrique: 'G', nom: "Composition de l'Assemblée et du Sénat", page: '/composition', ancien: null, resume: "Effectifs des groupes politiques de l'Assemblée nationale et du Sénat, à la date de votre choix.",
    aussi: { C: { nom: 'Composition du Conseil constitutionnel', page: '/composition#conseil', resume: "Membres du Conseil constitutionnel en fonction à la date de votre choix, avec l'autorité qui les a nommés." } } },
  { code: 'G4', rubrique: 'G', nom: "Dissolutions d'associations et de groupements", page: '/indicateurs/dissolutions', ancien: 'DS', resume: "Associations et groupements de fait dissous par décret du Gouvernement depuis 2000, et issue des recours devant le Conseil d'État." },
  { code: 'G5', rubrique: 'G', nom: "Ordonnances de l'article 38", page: '/indicateurs/ordonnances', ancien: 'OR', resume: "Ordonnances prises par le Gouvernement à la place de la loi, sur habilitation du Parlement, depuis 2000, et part ratifiée par une loi dans les 3 ans." },
  { code: 'G6', rubrique: 'G', nom: "Régimes d'exception", page: '/indicateurs/regimes-exception', ancien: 'RE', resume: "Jours passés sous l'état d'urgence et sous l'état d'urgence sanitaire depuis 1990, chaque épisode avec son territoire et ses textes." },
  { code: 'G7', rubrique: 'G', nom: 'Procédure accélérée', page: '/indicateurs/procedure-acceleree', ancien: 'PA', resume: "Part des lois promulguées depuis 2017 dont le Gouvernement a engagé la procédure accélérée, qui réduit à une lecture par assemblée l'examen avant la commission mixte paritaire." },
  { code: 'G8', rubrique: 'G', nom: 'Article 44 : amendements écartés et vote bloqué', page: '/indicateurs/article-44', ancien: null, resume: "Recours du Gouvernement à l'article 44 de la Constitution à l'Assemblée nationale : refus d'examiner les amendements non soumis à la commission (alinéa 2) et vote bloqué (alinéa 3), lus dans chaque compte rendu." },
  { code: 'C1', rubrique: 'C', nom: 'Contrôle des lois avant leur promulgation', page: '/indicateurs/conseil-constitutionnel', ancien: 'I3', resume: "Lois soumises au Conseil constitutionnel avant leur promulgation, et part de celles qui ont été censurées au moins en partie." },
  { code: 'C2', rubrique: 'C', nom: 'Atteintes aux droits et libertés', page: '/indicateurs/droits-et-libertes', ancien: 'H', resume: "Lois promulguées depuis 2010 dont au moins une disposition a été censurée pour atteinte aux droits et libertés." },
  { code: 'C3', rubrique: 'C', nom: 'Censures par famille de normes', page: '/indicateurs/droits-et-libertes/familles', ancien: 'C1', resume: "Lois censurées sur le fond, classées selon ce que protège la règle méconnue (libertés, égalité, garanties pénales…)." },
  { code: 'C4', rubrique: 'C', nom: 'Lois jamais examinées', page: '/indicateurs/droits-et-libertes/lois-jamais-examinees', ancien: 'C3a', resume: "Lois promulguées depuis 2010 qui n'ont jamais été soumises au Conseil constitutionnel." },
  { code: 'C5', rubrique: 'C', nom: 'Lois censurées sans contrôle préalable', page: '/indicateurs/droits-et-libertes/censures-qpc-sans-controle-prealable', ancien: 'C3b', resume: "Lois censurées après leur entrée en vigueur, sur une question prioritaire de constitutionnalité, sans avoir été examinées avant." },
  { code: 'C6', rubrique: 'C', nom: 'Cavaliers législatifs', page: '/indicateurs/conseil-constitutionnel/cavaliers', ancien: 'C5', resume: "Articles censurés parce qu'ils n'avaient pas leur place dans la loi (« cavaliers législatifs »)." },
  { code: 'C7', rubrique: 'C', nom: 'Nominations au Conseil constitutionnel', page: '/indicateurs/conseil-constitutionnel/nominations', ancien: null, resume: "Membres nommés depuis 1959, autorité et personne qui l'exerçait, parcours publié par le Conseil, et votes des commissions des lois depuis 2010." },
  { code: 'R1', rubrique: 'R', nom: 'Cour européenne des droits de l’homme : arrêts contre la France', page: '/indicateurs/cedh', ancien: null, resume: "Arrêts de la Cour européenne des droits de l'homme contre la France depuis 2010, par année et par article violé, chacun lié à HUDOC avec l'état de son exécution." },
  { code: 'D1', rubrique: 'D', nom: 'Familles de termes', page: '/indicateurs/listes-de-mots/familles', ancien: 'L6', resume: "Termes concurrents pour nommer un même sujet (par exemple « clandestins » ou « étrangers sans titre de séjour ») : la part de chacun, année après année." },
  { code: 'D2', rubrique: 'D', nom: 'Disqualifier les arbitres', page: '/indicateurs/listes-de-mots/disqualifier-les-arbitres', ancien: 'L7', resume: "Expressions qui mettent en cause la légitimité des juges et des autres arbitres de la vie publique." },
  { code: 'D3', rubrique: 'D', nom: 'Hors de la communauté politique', page: '/indicateurs/listes-de-mots/hors-de-la-communaute-politique', ancien: 'L8 a', resume: "Expressions qui placent un adversaire hors de la communauté politique." },
  { code: 'D4', rubrique: 'D', nom: 'Réception en séance', page: '/indicateurs/listes-de-mots/reception', ancien: null, resume: "Part des emplois de chaque liste suivis d'applaudissements, ou de protestations et exclamations, comparée à un passage ordinaire de la même législature." },
  { code: 'D5', rubrique: 'D', nom: "Cadres de la guerre et de l'exception", page: '/indicateurs/listes-de-mots/cadres-de-la-guerre-et-de-l-exception', ancien: 'L9', resume: "Cadres de la guerre et de l'exception (« état d'urgence », « réarmement »…) appliqués à la vie civile, et nombre de domaines auxquels ils s'appliquent." },
  { code: 'd1', rubrique: 'D', nom: "Premier emploi d'une expression", page: null, ancien: 'L1', resume: "Date et auteur du premier emploi d'une expression depuis juin 2017." },
  { code: 'd2', rubrique: 'D', nom: 'Emplois comptés', page: null, ancien: 'L3', resume: "Nombre d'emplois d'une expression, sans les citations mises à distance ni les passages hors sujet." },
  { code: 'd3', rubrique: 'D', nom: 'Nombre de groupes', page: null, ancien: 'L4', resume: "Nombre de groupes politiques différents qui emploient une expression." },
  { code: 'd4', rubrique: 'D', nom: 'Séances distinctes', page: null, ancien: null, resume: "Nombre de séances différentes où une expression ou un terme est employé." },
]

export const indicateurParCode = (code: string) => INDICATEURS.find(i => i.code === code)
export const indicateurParAncien = (ancien: string) => INDICATEURS.find(i => i.ancien === ancien)

// Adresses des pages de méthode et ancres des définitions, en mots (phase A du plan du 29/11/2026, réponse du
// porteur) : ni code de travail ni code public, car les deux se recouvrent (l'ancien C1 est le C3 public). Les
// anciennes adresses (/methode/i1) sont redirigées, les anciennes ancres (#indicateur-I1) gardées à côté.
export const SLUGS_METHODE: Record<string, string> = {
  I1: '49-3', I2: 'motions-de-censure', I3: 'controle-des-lois', H: 'droits-et-libertes', C1: 'familles-de-normes',
  C3a: 'lois-jamais-examinees', C3b: 'censures-sans-controle-prealable', C5: 'cavaliers', FC: 'facteurs-confondants',
  DS: 'dissolutions', OR: 'ordonnances', PA: 'procedure-acceleree', RE: 'regimes-exception', HI: '49-3-et-motions-depuis-1958', HC: 'censures-depuis-1959', L1: 'premier-emploi', L3: 'emplois-comptes', L4: 'nombre-de-groupes', L6: 'familles-de-termes',
  L7: 'disqualifier-les-arbitres', L8a: 'hors-de-la-communaute-politique', L9: 'cadres-de-la-guerre-et-de-l-exception',
}
const compact = (ancien: string) => ancien.replace(/\s/g, '')
export const slugMethode = (ancien: string) => SLUGS_METHODE[compact(ancien)] ?? compact(ancien).toLowerCase()
export const ancreIndicateur = (ancien: string) => `indicateur-${slugMethode(ancien)}`
export const ancienneAncre = (ancien: string) => `indicateur-${compact(ancien)}`
// Indicateurs qui ont une page « Comment ce chiffre est produit » propre ; les listes de mots en ont une commune
export const AVEC_METHODE = ['I1', 'I2', 'I3', 'H', 'C1', 'C3a', 'C3b', 'C5', 'FC', 'DS', 'OR', 'PA', 'RE', 'HI', 'HC']
export const cheminMethode = (ancien: string) =>
  AVEC_METHODE.includes(compact(ancien)) ? `/methode/${slugMethode(ancien)}` : '/methode/listes-de-mots'
export const ancienDeSlug = (slug: string) => Object.entries(SLUGS_METHODE).find(([, s]) => s === slug)?.[0]

// Textes datés (définitions fixées a priori, lues dans l'API) : on ne les réécrit pas, mais leurs codes de
// travail sont traduits à l'affichage en codes publics, en un seul passage (C1 → C3 ne doit pas redevenir C3 → …).
// Hypothèses et facteurs confondants : nommés en mots (§ 3.4).
const ANCIEN_VERS_PUBLIC: Record<string, string> = {
  ...Object.fromEntries(INDICATEURS.filter(i => i.ancien).map(i => [i.ancien!, i.code])),
  H0: "l'hypothèse contraire", FC: 'facteurs confondants',
}
const MOTIF_ANCIENS = /(?<![\p{L}\d/-])(L8 ?a|C3a|C3b|H0|I[1-3]|C1|C5|L[134679]|H|FC)(?![\p{L}\d])/gu
export const codesPublics = (texte: string): string => texte
  .replace(/\bl['’]hypothèse contraire H0\b/g, "l'hypothèse contraire")
  .replace(/\bl['’]hypothèse H0\b/g, "l'hypothèse contraire")
  .replace(/\bl['’]hypothèse H\b/g, "l'hypothèse")
  .replace(MOTIF_ANCIENS, c => ANCIEN_VERS_PUBLIC[c.replace(/^L8 ?a$/, 'L8 a')] ?? c)
