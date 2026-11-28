// Refus de la mesure d'audience : un indicateur dans le stockage local du navigateur, jamais envoyé au serveur.
export const MESURE_REFUSEE = 'mesure-audience-refusee'

export function mesureRefusee(): boolean {
  try {
    return localStorage.getItem(MESURE_REFUSEE) === '1'
  }
  catch {
    return false
  }
}

export function choisirMesure(refuser: boolean): void {
  try {
    if (refuser) localStorage.setItem(MESURE_REFUSEE, '1')
    else localStorage.removeItem(MESURE_REFUSEE)
  }
  catch {
    // Stockage local indisponible (navigation privée stricte) : rien à enregistrer.
  }
}
