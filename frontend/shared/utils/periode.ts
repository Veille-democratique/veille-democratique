// Période étudiée : SEULE définition côté site (revues n° 3 et n° 4, S1), partagée par les pages et le serveur
// Nitro (sitemap, llms.txt). Côté données : backend/indicateurs/calcul.py, LEGISLATURES_JALON ; un test du
// backend vérifie que les deux listes sont identiques. Ajouter une législature est une décision de cadrage.
export const LEGISLATURES = ['15', '16', '17']

/** « 15e, 16e et 17e » */
export const periodeEnumeree = () => LEGISLATURES.map(l => `${l}e`).join(', ').replace(/, ([^,]*)$/, ' et $1')
/** « 15e à 17e » */
export const periodeBornes = () => `${LEGISLATURES[0]}e à ${LEGISLATURES.at(-1)}e`

/** Début de la phrase-réponse selon le niveau affiché (gabarit du jalon 4) : « Depuis juin 2017 »,
 * « Pendant la 17e législature », « Pendant l'année parlementaire 2024-2025 (17e législature) ». */
export const periodeAffichee = (legislature?: number, annee?: string) => annee
  ? `Pendant l'année parlementaire ${annee} (${legislature}e législature)`
  : legislature ? `Pendant la ${legislature}e législature` : 'Depuis juin 2017'
