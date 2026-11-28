/** Formate un nombre à la française (espace insécable fine pour les milliers). */
export function nombreFr(valeur: number): string {
  return new Intl.NumberFormat('fr-FR').format(valeur)
}
