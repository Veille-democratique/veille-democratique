// Jalon 5 : chambre lue dans l'adresse (?chambre=senat ; l'Assemblée par défaut). Les chiffres des deux chambres sont
// séparés, au choix du lecteur, jamais additionnés (décision du porteur du 22/11/2026) ; le Sénat se lit par année,
// faute de législatures comparables.
export type Chambre = 'an' | 'senat'

export const TEXTES_CHAMBRE = {
  an: {
    nom: 'Assemblée nationale', de: "de l'Assemblée nationale", hemicycle: "l'hémicycle de l'Assemblée nationale",
    parlementaires: 'députés', parlementaire: 'député', un: 'un député',
    source: "comptes rendus intégraux de la séance publique de l'Assemblée nationale : pages publiées sur assemblee-nationale.fr "
      + 'de 2010 à juin 2017, puis données ouvertes (data.assemblee-nationale.fr), 13e à 17e législatures',
  },
  senat: {
    nom: 'Sénat', de: 'du Sénat', hemicycle: "l'hémicycle du Sénat",
    parlementaires: 'sénateurs', parlementaire: 'sénateur', un: 'un sénateur',
    source: 'comptes rendus intégraux de la séance publique du Sénat (data.senat.fr), depuis 2010',
  },
} as const

export function useChambre() {
  const route = useRoute()
  const chambre = computed<Chambre>(() => route.query.chambre === 'senat' ? 'senat' : 'an')
  const senat = computed(() => chambre.value === 'senat')
  /** Paramètres de l'API et des liens : rien pour l'Assemblée (adresses inchangées), ?chambre=senat sinon. */
  const requete = computed<Record<string, string>>(() => senat.value ? { chambre: 'senat' } : {})
  const t = computed(() => TEXTES_CHAMBRE[chambre.value])
  /** Lien vers une page des listes dans la même chambre. */
  const lien = (path: string, query: Record<string, string | number> = {}, hash?: string) =>
    ({ path, query: { ...query, ...requete.value }, ...(hash ? { hash } : {}) })
  return { chambre, senat, requete, t, lien }
}
