// Chiffres clés (plan de communication du 22/12/2026, étape 1) : dix phrases datées, prêtes à citer. La page
// /chiffres-cles et les images d'aperçu des liens partagés (server/routes/apercu) lisent la même liste, calculée
// depuis les indicateurs publiés. Règles : aucun chiffre des listes de mots ; pour les faits comptés par
// législature, seulement des législatures terminées (la source de la 17e peut être en retard, voir AvisSourceFigee) ;
// aucun adjectif ni comparaison ; le champ de chaque compte est écrit à côté.

export interface ValeurLue { periode: string; ventilation: string; serie?: string; valeur: string; numerateur: number | null; incomplet?: boolean }
export interface IndicateurLu { date_calcul: string; valeurs: ValeurLue[] }
export type Lus = Partial<Record<CodeLu, IndicateurLu | null>>

/** Indicateurs lus, avec leur type de période dans l'API. */
export const LECTURES = {
  HI: 'legislature', I1: 'legislature', I3: 'legislature', PA: 'legislature', C5: 'legislature',
  C3a: 'annee_promulgation', OR: 'annee', RE: 'annee', DS: 'annee',
} as const
export type CodeLu = keyof typeof LECTURES

export interface ChiffreCle {
  cle: string
  /** Nombre mis en avant (« 60,2 % ») et ce qu'il compte, en quelques mots (image d'aperçu). */
  grand: string
  legende: string
  /** Phrase complète, compréhensible seule. */
  phrase: string
  /** Ce que le compte couvre et ne couvre pas. */
  champ: string
  source: string
  /** Page de l'indicateur. */
  page: string
  /** Date du calcul (horodatage de l'API). */
  date: string
}

/** Dernière législature terminée, à changer à la main quand la 17e s'achèvera. */
const CLOSE = '16'
const CLOSE_TEXTE = '16e\u00a0législature (juin\u00a02022 – juin\u00a02024)'
const SERIE_CITE = 'decision_cite_loi'

const nb = (n: number) => n.toLocaleString('fr-FR')
const pct = (n: number, d: number) => `${(100 * n / d).toLocaleString('fr-FR', { maximumFractionDigits: 1 })}\u00a0%`

/** Valeur entière d'une ligne ; erreur si elle manque : une phrase n'est jamais publiée avec un zéro par défaut. */
function lire(r: IndicateurLu, periode: string, ventilation: string, serie = ''): number {
  const v = r.valeurs.find(x => x.periode === periode && x.ventilation === ventilation && (x.serie ?? '') === serie)
  if (!v) throw new Error(`valeur absente : ${periode} ${ventilation}`)
  return v.numerateur ?? Number(v.valeur)
}
const somme = (r: IndicateurLu, ventilation: string, garder: (v: ValeurLue) => boolean = () => true) =>
  r.valeurs.filter(v => v.ventilation === ventilation && !v.serie && garder(v)).reduce((t, v) => t + (v.numerateur ?? Number(v.valeur)), 0)

type Fabrique = (r: IndicateurLu) => Omit<ChiffreCle, 'cle' | 'page' | 'date'>
const AN = 'Assemblée nationale'
const CC = 'Conseil constitutionnel (fonds CONSTIT de la DILA)'
const JO = 'Journal officiel (fonds JORF de la DILA)'
const terminee = (v: ValeurLue) => Number(v.periode) <= Number(CLOSE)

export const FABRIQUES: { cle: string; code: CodeLu; page: string; apercu?: boolean; faire: Fabrique }[] = [
  { cle: '49-3-depuis-1958', code: 'HI', page: '/indicateurs/49-3', apercu: true, faire: (r) => {
    const n = somme(r, 'engagements', terminee)
    return { grand: nb(n), legende: 'engagements de responsabilité au titre du 49.3, de 1958 à juin\u00a02024',
      phrase: `De 1958 à juin\u00a02024, le Gouvernement a engagé ${nb(n)}\u00a0fois sa responsabilité sur un texte au titre de l'article\u00a049, alinéa\u00a03, de la Constitution, dont ${lire(r, '9', 'engagements')}\u00a0fois pendant la 9e\u00a0législature (1988-1993) et ${lire(r, CLOSE, 'engagements')}\u00a0fois pendant la 16e (2022-2024).`,
      champ: 'Législatures terminées (1re à 16e). Un même texte peut donner lieu à plusieurs engagements. Depuis 2008, le 49.3 est limité aux textes budgétaires et à un autre texte par session.', source: AN }
  } },
  { cle: '49-3-textes', code: 'I1', page: '/indicateurs/49-3/16', faire: (r) => {
    const n = lire(r, CLOSE, 'total'), t = lire(r, CLOSE, 'textes_distincts'), b = lire(r, CLOSE, 'budgetaire')
    return { grand: nb(n), legende: `engagements du 49.3 sur ${t}\u00a0textes, pendant la 16e\u00a0législature`,
      phrase: `Pendant la ${CLOSE_TEXTE}, les ${n}\u00a0engagements de responsabilité au titre du 49.3 ont porté sur ${t}\u00a0textes différents ; ${b}\u00a0de ces engagements concernaient des textes budgétaires.`,
      champ: 'Un engagement est compté à chaque lecture ou partie de texte. Textes budgétaires : lois de finances, de financement de la sécurité sociale, rectificatives et de résultats de gestion.', source: AN }
  } },
  { cle: 'motions-de-censure', code: 'HI', page: '/indicateurs/motions-de-censure', apercu: true, faire: (r) => {
    const n = somme(r, 'motions_alinea_2', terminee) + somme(r, 'motions_alinea_3', terminee), a = somme(r, 'motions_adoptees', terminee)
    return { grand: nb(n), legende: `motions de censure déposées de 1958 à juin\u00a02024, dont ${a}\u00a0adoptée${a > 1 ? 's' : ''}`,
      phrase: `De 1958 à juin\u00a02024, ${nb(n)}\u00a0motions de censure ont été déposées à l'Assemblée nationale ; ${a === 1 ? 'une' : a}\u00a0a été adoptée, en octobre\u00a01962.`,
      champ: "Législatures terminées (1re à 16e) : la motion adoptée le 4\u00a0décembre\u00a02024, pendant la 17e, n'est pas dans ce compte. Motions des alinéas\u00a02 et 3 de l'article\u00a049.", source: AN }
  } },
  { cle: 'procedure-acceleree', code: 'PA', page: '/indicateurs/procedure-acceleree', apercu: true, faire: (r) => {
    const k = lire(r, CLOSE, 'acceleree'), n = lire(r, CLOSE, 'lois')
    return { grand: pct(k, n), legende: 'des lois de la 16e\u00a0législature adoptées en procédure accélérée, hors traités et lois budgétaires',
      phrase: `Pendant la ${CLOSE_TEXTE}, ${k}\u00a0des ${n}\u00a0lois promulguées, hors traités et lois budgétaires (${pct(k, n)}), avaient fait l'objet de la procédure accélérée, engagée par le Gouvernement.`,
      champ: 'Lois ordinaires et organiques ; lois de traités, de finances, de financement de la sécurité sociale et constitutionnelles exclues.', source: AN }
  } },
  { cle: 'ordonnances', code: 'OR', page: '/indicateurs/ordonnances', apercu: true, faire: (r) => {
    const annees = r.valeurs.filter(v => v.ventilation === 'ratifiees_3_ans' && !v.incomplet).map(v => v.periode).sort()
    const dedans = (v: ValeurLue) => annees.includes(v.periode)
    const n = somme(r, 'ordonnances', dedans), k = somme(r, 'ratifiees_3_ans', dedans), fin = annees.at(-1)
    if (!n || !fin) throw new Error('ordonnances : aucune année complète')
    return { grand: pct(k, n), legende: `des ordonnances de 2000 à ${fin} ratifiées par une loi dans les 3\u00a0ans`,
      phrase: `Sur les ${nb(n)}\u00a0ordonnances de l'article\u00a038 de la Constitution prises de 2000 à ${fin}, ${nb(k)} (${pct(k, n)}) ont été ratifiées par une loi dans les trois ans.`,
      champ: "Années dont le délai de trois ans est écoulé. Ratification expresse seulement : une ratification implicite ou partielle n'est pas comptée. Ordonnances de l'article\u00a074-1 (outre-mer) exclues.", source: JO }
  } },
  { cle: 'regimes-exception', code: 'RE', page: '/indicateurs/regimes-exception', apercu: true, faire: (r) => {
    const u = somme(r, 'jours_urgence'), s = somme(r, 'jours_sanitaire')
    return { grand: nb(u), legende: "jours sous l'état d'urgence depuis 1990, sur tout ou partie du territoire",
      phrase: `Depuis 1990, l'état d'urgence s'est appliqué ${nb(u)}\u00a0jours sur tout ou partie du territoire français ; l'état d'urgence sanitaire, créé en 2020, ${nb(s)}\u00a0jours.`,
      champ: "Deux régimes distincts, jamais additionnés. Un jour compte dès qu'une partie du territoire est concernée, outre-mer compris.", source: JO }
  } },
  { cle: 'dissolutions', code: 'DS', page: '/indicateurs/dissolutions', apercu: true, faire: (r) => {
    const g = somme(r, 'groupements'), d = somme(r, 'decrets')
    return { grand: nb(g), legende: 'associations et groupements de fait dissous par décret depuis 2000',
      phrase: `Depuis 2000, ${nb(g)}\u00a0associations et groupements de fait ont été dissous par ${nb(d)}\u00a0décrets.`,
      champ: "Article\u00a0L.\u00a0212-1 du code de la sécurité intérieure et loi du 10\u00a0janvier\u00a01936. Associations de supporters exclues. Décrets annulés ou suspendus ensuite par le Conseil d'État compris.", source: JO }
  } },
  { cle: 'controle-des-lois', code: 'I3', page: '/indicateurs/conseil-constitutionnel', apercu: true, faire: (r) => {
    const n = lire(r, CLOSE, 'deferees'), k = lire(r, CLOSE, 'censures'), p = lire(r, CLOSE, 'lois_promulguees')
    return { grand: `${k} sur ${n}`, legende: 'lois soumises au Conseil constitutionnel et censurées au moins en partie, 16e\u00a0législature',
      phrase: `Pendant la ${CLOSE_TEXTE}, ${n}\u00a0lois ont été soumises au Conseil constitutionnel avant leur promulgation ; ${k}\u00a0ont été censurées au moins en partie. Sur la même période, ${p}\u00a0lois ont été promulguées, hors traités.`,
      champ: 'Lois ordinaires et organiques ; lois de traités et constitutionnelles exclues. Les lois organiques sont toujours soumises au Conseil.', source: CC }
  } },
  { cle: 'lois-jamais-examinees', code: 'C3a', page: '/indicateurs/droits-et-libertes/lois-jamais-examinees', apercu: true, faire: (r) => {
    const n = lire(r, 'ensemble', 'lois'), k = lire(r, 'ensemble', 'jamais', SERIE_CITE), bas = lire(r, 'ensemble', 'jamais', 'avec_lois_visees')
    return { grand: `${Math.round(100 * bas / n)} à ${Math.round(100 * k / n)}\u00a0%`, legende: 'des lois promulguées depuis 2010 jamais examinées par le Conseil constitutionnel, hors traités et lois organiques',
      phrase: `Sur les ${nb(n)}\u00a0lois promulguées depuis le 1er\u00a0janvier\u00a02010, hors traités, lois organiques et constitutionnelles, entre ${nb(bas)} et ${nb(k)} (${pct(bas, n)} à ${pct(k, n)}) n'ont jamais été examinées par le Conseil constitutionnel, ni avant leur promulgation, ni ensuite sur une question prioritaire de constitutionnalité (QPC).`,
      champ: "Lois ordinaires, de finances et de financement de la sécurité sociale ; lois organiques, de traités et constitutionnelles exclues. Fourchette : certaines décisions QPC visent un article de code sans nommer la loi. Les lois récentes ont eu moins de temps pour être contestées.", source: `${CC}, Sénat` }
  } },
  { cle: 'cavaliers', code: 'C5', page: '/indicateurs/conseil-constitutionnel/cavaliers', apercu: true, faire: (r) => {
    const a = somme(r, 'articles/total'), l = somme(r, 'lois_avec/total'), d = somme(r, 'lois_deferees')
    return { grand: nb(a), legende: "articles de loi censurés depuis 2010 parce qu'ils n'avaient pas leur place dans la loi",
      phrase: `Depuis 2010, le Conseil constitutionnel a censuré ${nb(a)}\u00a0articles parce qu'ils n'avaient pas leur place dans la loi ou y avaient été ajoutés trop tard. Ils figuraient dans ${nb(l)}\u00a0des ${nb(d)}\u00a0lois soumises au Conseil.`,
      champ: 'Cavaliers législatifs, cavaliers financiers ou sociaux et règle de l\'entonnoir. Un article censuré en partie compte pour un.', source: CC }
  } },
]

/** Chiffres clés calculables avec les indicateurs lus ; un indicateur absent ou incomplet retire sa phrase. */
export function chiffresCles(lus: Lus, cles?: string[]): ChiffreCle[] {
  return FABRIQUES.filter(f => !cles || cles.includes(f.cle)).flatMap((f) => {
    const r = lus[f.code]
    if (!r) return []
    try { return [{ cle: f.cle, page: f.page, date: r.date_calcul, ...f.faire(r) }] } catch { return [] }
  })
}

/** Image d'aperçu d'une page : seulement les pages d'indicateur qui ont un chiffre clé, à leur adresse exacte. */
export const cleApercu = (chemin: string) => FABRIQUES.find(f => f.apercu && f.page === (chemin.replace(/\/+$/, '') || '/'))?.cle
