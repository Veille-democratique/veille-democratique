import { indicateurParAncien } from '#shared/utils/indicateurs'
import { guillemets } from '#shared/utils/typographie'
// Jalon 3 (listes de mots) : constantes partagées par les pages. Sources : docs/jalon3/jalon3-definitions.md
// (§§ 4, 7, 7 bis, 11) ; mesures de la v7 recalculées depuis data/jalon3 (référence v7 et passages haiku-v7).

export type Classe = 'emploi' | 'mise_a_distance' | 'hors_sujet' | 'indecis'
export const CLASSES: Classe[] = ['emploi', 'mise_a_distance', 'hors_sujet', 'indecis']
export const NOMS_CLASSES: Record<Classe, string> = {
  emploi: 'emploi', mise_a_distance: 'mise à distance', hors_sujet: 'hors sujet', indecis: 'indécis',
}

/** Mesure de la fiabilité des consignes v7 (18-19/11/2026) : référence neuve de 179 occurrences classées à la main
 * par l'agent avant le modèle (graines 2026111807 et 20261118071), deux passages du modèle ; L7 à part (49). */
export const MESURE_V7 = {
  reference: 179,
  dontI8b: 60,
  emploisEtMises: 136,
  passages: [
    // c1 : emplois et mises à distance de la référence (136) bien classés ; compte : décision « compté ou non »
    { nom: 'premier passage', c1: 125, compte: 169, i8b: 54 },
    { nom: 'second passage', c1: 130, compte: 174, i8b: 56 },
  ],
  // lignes : classe de la référence ; colonnes : classe du modèle (premier passage), ordre de CLASSES
  confusions: [
    [110, 2, 6, 0],
    [2, 15, 1, 0],
    [0, 0, 43, 0],
    [0, 0, 0, 0],
  ],
  l7: { total: 49, accords: [46, 45] },
  // L8 a, référence neuve de 60 (graine 2026111901) comparée au classement v7 du corpus (19/11/2026)
  l8a: { total: 60, compte: 56, emploisReference: 38, emploisModele: 42, aTort: 4, relus: 344, corriges: 33 },
}

/** Mesure des consignes v9 (26/11/2026), famille « surveillance de l'espace public » : référence de 60 occurrences
 * (six par terme, deux chambres, graine 2026112603) classées à la main par l'agent avant le modèle, deux passages. */
export const MESURE_V9 = {
  reference: 60,
  emploisEtMises: 56,
  corpus: 3656,
  passages: [
    { nom: 'premier passage', c1: 54, compte: 56 },
    { nom: 'second passage', c1: 53, compte: 56 },
  ],
}

// Liste « cadres de la guerre et de l'exception » (26/11/2026, définitions § 5.3) : six cadres mesurés, deux retirés
// (hors sujet au-delà de 50 %), seuils jugés sur les quatre restants (décision du porteur)
export const MESURE_V10 = {
  reference: 60,
  emploisEtMises: 38,
  retenus: { reference: 40, emploisEtMises: 34, domaines: 20, domainesJustes: 20 },
  corpus: 689, // 690 classées le 26/11, moins « état d'urgence bien singulier » (correction du 27/11)
  passages: [
    { nom: 'premier passage', c1: 36, compte: 53, c1Retenus: 32, compteRetenus: 36 },
    { nom: 'second passage', c1: 36, compte: 54, c1Retenus: 32, compteRetenus: 37 },
  ],
  horsSujet: [
    { cadre: 'économie de guerre', n: 9, retire: true },
    { cadre: 'guerre contre une cible', n: 7, retire: true },
    { cadre: 'réarmement + domaine', n: 3, retire: false },
    { cadre: "état d'urgence + domaine", n: 2, retire: false },
    { cadre: 'union sacrée', n: 1, retire: false },
    { cadre: 'nous sommes en guerre', n: 0, retire: false },
  ],
}

export const pourcentage = (n: number, d: number) =>
  `${(100 * n / d).toLocaleString('fr-FR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} %`

// ---------- réponses de l'API /api/listes ----------

// relecture : relecture continue de L7 et L8 a par la revue de nuit (épreuve D3, 21/11/2026)
export interface Relecture { jusqu_au: string; a_relire: number }
export interface Contexte { consignes: string; import: string; modele: string; relecture?: Record<string, Relecture> }
/** « séances jusqu'au 18 novembre 2026 », et les occurrences plus récentes pas encore relues s'il y en a. */
export function etatRelecture(r: Relecture | undefined, quoi = 'occurrence'): string {
  if (!r) return ''
  const attente = r.a_relire ? `, sauf ${r.a_relire} ${r.a_relire > 1 ? `${quoi}s` : quoi} plus récente${r.a_relire > 1 ? 's' : ''}, en attente` : ''
  return `séances jusqu'au ${dateFr(r.jusqu_au)}${attente}`
}
export interface Comptes {
  emploi: number; mise_a_distance: number; hors_sujet: number; indecis: number; interruptions: number; gouvernement: number
  /** séances distinctes où la liste ou le terme est employé (d4) */
  seances: number
}
export interface Extrait {
  uid: string; chambre?: 'an' | 'senat'; jour: string; legislature: number | null; url: string; forme: string; extrait: string; debut: number; fin: number
  categorie: 'depute' | 'senateur' | 'gouvernement' | 'autre'; orateur: string; qualite: string; groupe: string; interruption: boolean
  fiche?: string // fiche du député ou du sénateur sur le site de sa chambre (27/11/2026)
  classe: Classe; justification: string; corrige: boolean; motif_correction: string
  expressions?: string[] // slugs des expressions de l'extrait (L7 : filtre par expression)
}
export type PremierEmploi = ({ date_donnee: true } & Extrait) | { date_donnee: false } | null
export interface ParLegislature extends Comptes {
  legislature: number
  // emplois par catégorie exclusive d'orateur (graphiques, relecture du 20/11/2026)
  orateurs?: { deputes: number; interruptions: number; gouvernement: number; autres: number }
}
// Termes de L6 : comptes par année et législature (deux lignes les années de changement), décision du 20/11/2026
export interface ParAnnee extends ParLegislature { annee: number }
export interface ExpressionResume extends Comptes {
  expression: string; slug: string; variantes: string[]; par_legislature: ParLegislature[]
  premier_emploi: PremierEmploi; premier_emploi_gouvernement: PremierEmploi
}
export interface ListeResume extends Comptes {
  liste: string; code: string; adresse: string; intitule: string; famille: boolean; expressions: number
}

export const LIBELLES_CATEGORIES: Record<Extrait['categorie'], string> = {
  depute: 'député', senateur: 'sénateur', gouvernement: 'membre du Gouvernement', autre: 'autre orateur',
}

/** Orateur tel qu'il est affiché : nom et groupe pour un député ou un sénateur (libellé du groupe à la date), nom et qualité pour un membre du Gouvernement,
 * qualité seule pour un autre orateur (modèle de données, § 7). */
export function orateur(o: Extrait): string {
  return o.categorie === 'autre' ? (o.qualite || 'autre orateur') : o.orateur + suiteOrateur(o)
}

/** Ce qui suit le nom de l'orateur : groupe d'un parlementaire, qualité d'un membre du Gouvernement. */
export function suiteOrateur(o: Pick<Extrait, 'categorie' | 'groupe' | 'qualite'>): string {
  if (o.categorie === 'depute' || o.categorie === 'senateur') return o.groupe ? ` (${o.groupe === 'NI' ? 'non inscrit' : o.groupe})` : ''
  if (o.categorie === 'gouvernement') return o.qualite ? `, ${o.qualite}` : ''
  return ''
}

/** Motif d'une correction de relecture sans sa provenance interne (« L8 a, relecture de tous les emplois par
 * l'agent (19/11) : ») : la relecture est décrite sur la page de méthode. Tout ce qui précède le premier « : ». */
export const motifLisible = (m: string) => m.replace(/^[IL]\d[^:«]*?\s:\s/u, '').replace(/\.$/, '')

/** Nom public d'une liste à partir du code servi par l'API (L6, L7, L8 a), sans code (jalon 4, § 3.4). */
export const nomListe = (code: string, intitule = '') => indicateurParAncien(code)?.nom ?? intitule

// Noms des listes cités dans les textes écrits pendant la préparation (justifications du modèle, limites du
// registre), où elles portent les codes des consignes (I6, I7, I8a, I8b) ou de travail (L6, L7, L8 a). Traduits
// à l'affichage ; les textes eux-mêmes, publiés tels quels dans les exports, ne changent pas.
const NOMS_LISTES: Record<string, string> = {
  I6: 'des familles de termes', L6: 'des familles de termes', I7: '« Disqualifier les arbitres »', L7: '« Disqualifier les arbitres »',
  I8a: '« Hors de la communauté politique »', L8a: '« Hors de la communauté politique »', I8b: '« Régimes autoritaires »',
  I9: "« Cadres de la guerre et de l'exception »", L9: "« Cadres de la guerre et de l'exception »",
}
export const listesEnMots = (t: string) => t
  .replace(/\b(la liste|la catégorie|la sous-liste|liste|catégorie|parts|dans) ([IL](?:6|7|8 ?[ab]|9))(?![\p{L}\d])/gu,
    (_, avant: string, code: string) => `${avant} ${NOMS_LISTES[code.replace(' ', '')] ?? code}`)
  .replace(/(?<![\p{L}\d/-])([IL](?:6|7|8 ?[ab]|9))(?![\p{L}\d])/gu, (_, code: string) => `la liste ${NOMS_LISTES[code.replace(' ', '')] ?? code}`)
  .replace(/(« [^»]+ ») (hors de la communauté politique|disqualifier les arbitres)\b/giu, (m, nom: string, suite: string) =>
    nom.toLowerCase().includes(suite.toLowerCase()) ? nom : m)

/** Nom en mots d'une liste du registre, qui garde les codes des consignes (jalon 4, lot 4). */
export const nomGroupeRegistre = (l: string) =>
  l.startsWith('I7 ') ? 'Disqualifier les arbitres'
  : l.startsWith('I8a ') ? 'Hors de la communauté politique'
  : l.startsWith('I8b ') ? 'Régimes autoritaires (sous-liste écartée)'
  : l.startsWith('I9 ') ? "Cadres de la guerre et de l'exception"
  : l.startsWith('famille ') ? `Famille « ${l.slice(8)} »`
  : 'Hors liste (jeu d\'essai)'

/** Ancre d'une fiche du registre (une fiche par liste et par expression). */
export const ancreRegistre = (...parties: string[]) => parties.join(' ').normalize('NFD').replace(/[\u0300-\u036f]/g, '')
  .toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')

/** Identifiant visé par une ancre d'adresse (« #… »), décodé ; null si l'ancre est vide ou mal encodée
 * (« #%E0 » : decodeURIComponent lève une URIError qui plantait la page du registre, revue de nuit du 28/11/2026). */
export function idDepuisAncre(hash: string): string | null {
  if (!hash || hash === '#') return null
  try { return decodeURIComponent(hash.replace(/^#/, '')) } catch { return null }
}

const FIN_DE_PHRASE = /[.!?…»)]$/u
const COLLE = /(?<=[\p{L}\d»)])([.!?…])(?=[\p{Lu}«])/gu
const espacer = (t: string) => t.replace(COLLE, '$1 ').replace(/(?<=[.!?…]\))(?=[\p{Lu}«])/gu, ' ')

/** Extrait coupé autour de l'expression, pour l'affichage seul (revue UX du 19/11/2026) : « … » aux coupures en
 * plein mot, espace rétablie entre deux paragraphes collés (« essentiel.Or ») ; le texte stocké ne change pas. */
export function decouperExtrait(o: Pick<Extrait, 'extrait' | 'debut' | 'fin'>, reaction?: [number, number] | null) {
  let avant = o.extrait.slice(0, o.debut)
  if (/^\p{Ll}/u.test(avant)) {
    const i = avant.search(/\s/)
    avant = '…' + (i >= 0 ? avant.slice(i + 1) : avant)
  }
  let apres = o.extrait.slice(o.fin)
  let coupe = apres.length
  if (apres && !FIN_DE_PHRASE.test(apres.trimEnd())) {
    const i = apres.search(/\s\S*$/)
    if (i > 0) coupe = i
    apres = (i > 0 ? apres.slice(0, i) : apres) + '…'
  }
  // guillemets protégés à l'affichage (typographie, 22/11/2026), le texte stocké ne change pas
  const montrer = (x: string) => guillemets(espacer(x))
  const parties = {
    avant: montrer(avant),
    mot: guillemets(o.extrait.slice(o.debut, o.fin)),
    apres: montrer(apres.replace(/^([.!?…])(?=[\p{Lu}«])/u, '$1 ')),
    reaction: '',
    suite: '',
  }
  // Note de réaction lue par la règle de la réception en séance (D4), mise en évidence si elle est affichée
  const a = reaction ? reaction[0] - o.fin : -1
  const b = reaction ? reaction[1] - o.fin : -1
  if (a >= 0 && b > a && b <= coupe) {
    parties.apres = montrer(apres.slice(0, a).replace(/^([.!?…])(?=[\p{Lu}«])/u, '$1 '))
    parties.reaction = montrer(apres.slice(a, b))
    parties.suite = montrer(apres.slice(b))
  }
  return parties
}

// Catégorie exclusive d'orateur des graphiques (interruptions d'abord) : un segment cliqué mène exactement
// aux extraits qu'il compte (relecture du porteur du 21/11/2026)
export type CategorieOrateur = 'deputes' | 'interruptions' | 'gouvernement' | 'autres'
export const NOMS_CATEGORIES: Record<CategorieOrateur, string> = {
  deputes: 'députés, hors interruptions',
  interruptions: 'interruptions',
  gouvernement: 'membres du Gouvernement, hors interruptions',
  autres: 'autres orateurs, hors interruptions',
}
// ?categorie de l'adresse : seules les clés propres comptent (« in » accepterait toString, constructor…,
// envoyés à l'API : revue n° 18, F1)
export function lireCategorie(v: unknown): CategorieOrateur | undefined {
  return typeof v === 'string' && Object.hasOwn(NOMS_CATEGORIES, v) ? v as CategorieOrateur : undefined
}

/** Famille de termes (L6) et ses termes, telles que les donne l'API (/api/listes/familles). */
export interface TermeL6 extends Comptes { expression: string; slug: string; par_annee: { annee: number; emploi: number; par_million: number | null; part: number | null }[] }
export interface FamilleL6 extends Comptes { liste: string; famille: string; slug: string; par_annee: { annee: number; emploi: number; mots: number; par_million: number | null }[]; termes: TermeL6[] }

/** Emplois d'une liste par groupe et par législature, rapportés aux sièges (Assemblée ; décision du 04/12/2026). */
export interface ParGroupe {
  legislature: number; groupe: string; libelle: string; couleur: string
  emplois: number; sieges_moyens: number; pour_100_sieges: number
}
