// Chiffres clés repris sur l'accueil et les pages de rubrique (jalon 4, lot 2), lus dans les indicateurs publiés :
// 17e législature (en cours), avec la date du dernier calcul.

export async function useChiffresCles() {
  // Les trois requêtes partent ensemble, puis un seul await : après un premier await, le contexte Nuxt est perdu
  // dans un composable (erreur NUXT_E1001 au rendu serveur)
  const [{ data: g1, error: e1 }, { data: g2, error: e2 }, { data: c1, error: e3 }] = await Promise.all([
    useIndicateur('I1', 'legislature'), useIndicateur('I2', 'legislature'), useIndicateur('I3', 'legislature')])
  exigerDonnees(e1, e2, e3)
  const dates = computed(() => [g1.value, g2.value, c1.value].map(i => i?.date_calcul).filter(Boolean) as string[])
  return {
    engagements: computed(() => nombre(g1.value, '17', 'total')),
    motionsDeposees: computed(() => nombre(g2.value, '17', 'deposees')),
    motionsAdoptees: computed(() => nombre(g2.value, '17', 'adoptees')),
    partCensures: computed(() => nombre(c1.value, '17', 'part_censures_deferees')),
    /** Même part pour les deux législatures précédentes : le chiffre de la 17e se lit par comparaison (épreuve de
     *  lecture du 29/11/2026 : seul, il passait pour une alarme alors qu'il est le plus bas des trois). */
    partCensures15: computed(() => nombre(c1.value, '15', 'part_censures_deferees')),
    partCensures16: computed(() => nombre(c1.value, '16', 'part_censures_deferees')),
    /** Date du plus ancien des calculs utilisés (les chiffres sont « au moins à jour à cette date »). */
    dateDonnees: computed(() => (dates.value.length ? dateFr(dates.value.sort()[0]!) : '')),
  }
}
