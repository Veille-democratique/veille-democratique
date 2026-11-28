// Filtres des extraits portés par l'adresse (?classe, ?leg, ?expr, ?orateur, ?annee, ?categorie), communs aux pages L7 et
// expression : chaque nombre des tableaux mène aux extraits qu'il compte (relecture du porteur du 20/11/2026).
import { CLASSES, NOMS_CATEGORIES, lireCategorie, type CategorieOrateur, type Classe } from '~/utils/listes'

export { NOMS_CATEGORIES, type CategorieOrateur }

export type OrateurFiltre = 'gouvernement' | 'interruptions'
export interface FiltresExtraits {
  classe?: Classe; leg?: number; expr?: string; orateur?: OrateurFiltre; annee?: number; categorie?: CategorieOrateur
}

// Sénat (jalon 5) : sénateurs, et pas d'interruptions (le Sénat ne les marque pas)
const NOMS_CATEGORIES_SENAT: Record<CategorieOrateur, string> = {
  deputes: 'sénateurs', interruptions: 'interruptions', gouvernement: 'membres du Gouvernement', autres: 'autres orateurs',
}

export function useFiltresExtraits(nomExpression: (slug: string) => string = s => s) {
  const route = useRoute()
  const filtres = computed<FiltresExtraits>(() => {
    const q = route.query
    return {
      classe: CLASSES.find(c => c === q.classe),
      leg: Number(q.leg) || undefined,
      expr: typeof q.expr === 'string' && q.expr ? q.expr : undefined,
      orateur: q.orateur === 'gouvernement' || q.orateur === 'interruptions' ? q.orateur : undefined,
      annee: Number(q.annee) || undefined,
      categorie: lireCategorie(q.categorie),
    }
  })
  // Paramètres d'adresse des filtres (la chambre choisie est gardée)
  function requeteFiltres(f: FiltresExtraits) {
    const query: Record<string, string> = {}
    if (route.query.chambre === 'senat') query.chambre = 'senat' // jalon 5 : on reste dans la chambre choisie
    if (f.classe) query.classe = f.classe
    if (f.leg) query.leg = String(f.leg)
    if (f.expr) query.expr = f.expr
    if (f.orateur) query.orateur = f.orateur
    if (f.annee) query.annee = String(f.annee)
    if (f.categorie) query.categorie = f.categorie
    return query
  }
  // Adresse des extraits : garde le niveau du graphique (?detail) ; la page des extraits repart à 1
  function versExtraits(f: FiltresExtraits, page = 1) {
    const query = requeteFiltres(f)
    if (route.query.detail) query.detail = String(route.query.detail)
    if (page > 1) query.page = String(page)
    return { query, hash: '#extraits' }
  }
  // Page d'extraits d'une liste (audit des pages Débats, 27/11/2026) : chaque nombre y mène avec ses filtres
  const versPageExtraits = (chemin: string) => (f: FiltresExtraits) => ({ path: chemin, query: requeteFiltres(f) })
  // Filtres appliqués, hors classe (boutons à part), chacun avec l'adresse sans lui
  const actifs = computed(() => {
    const f = filtres.value
    const res: { nom: string; sans: FiltresExtraits }[] = []
    if (f.leg) res.push({ nom: `${f.leg}e législature`, sans: { ...f, leg: undefined } })
    if (f.annee) res.push({ nom: `année ${f.annee}`, sans: { ...f, annee: undefined } })
    if (f.categorie) res.push({ nom: (route.query.chambre === 'senat' ? NOMS_CATEGORIES_SENAT : NOMS_CATEGORIES)[f.categorie], sans: { ...f, categorie: undefined } })
    if (f.expr) res.push({ nom: `« ${nomExpression(f.expr)} »`, sans: { ...f, expr: undefined } })
    if (f.orateur) res.push({ nom: f.orateur === 'gouvernement' ? 'membres du Gouvernement' : 'interruptions', sans: { ...f, orateur: undefined } })
    return res
  })
  return { filtres, versExtraits, versPageExtraits, actifs }
}
